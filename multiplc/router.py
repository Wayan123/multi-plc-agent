"""MCP stdio router that exposes several vendor PLC servers as one server."""
from __future__ import annotations

import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any, TextIO

from . import __version__, omron_coils
from .backend import Backend, BackendError, BackendRPCError, BackendSpec, PendingReply

PROTOCOL_VERSION = "2025-06-18"
LIST_TOOL = "list_plc_backends"

INSTRUCTIONS = (
    "multi-plc-agent routes to one MCP server per PLC engineering tool. Tool names start with the "
    "vendor prefix (mitsubishi_, siemens_, omron_). Call list_plc_backends first to see which "
    "backends started, their software and how many tools each exposes. Each backend keeps its own "
    "safety rules and approval flow; its instructions apply to its tools. Tools that act on a live "
    "PLC or delete project content are not exposed. Generated logic is not a substitute for "
    "hardware safety functions and must be reviewed and tested before use on equipment."
)


class Router:
    def __init__(self, specs: list[BackendSpec]):
        self.backends = [Backend(spec) for spec in specs]
        self._routes: dict[str, tuple[Backend, str]] = {}
        self._tools: list[dict[str, Any]] = []
        # Keeps an edit from landing between the duplicate-coil check and the save.
        self._omron_edits = {b.spec.name: threading.Lock() for b in self.backends if b.spec.vendor == "omron"}

    # -- lifecycle -------------------------------------------------------
    def start(self, client_info: dict[str, Any]) -> None:
        def launch(backend: Backend) -> None:
            try:
                backend.start(PROTOCOL_VERSION, client_info)
            except BackendError as error:
                backend.error = str(error) or "backend initialization failed"
                backend.stop()
        with ThreadPoolExecutor(max_workers=max(1, len(self.backends))) as pool:
            list(pool.map(launch, self.backends))
        self._index()

    def stop(self) -> None:
        for backend in self.backends:
            backend.stop()

    def _index(self) -> None:
        routes: dict[str, tuple[Backend, str]] = {}
        tools: list[dict[str, Any]] = [{
            "name": LIST_TOOL,
            "description": "List configured PLC backends: vendor, software, start status, server identity and exposed tool count.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        }]
        # Distinct prefixes can still produce the same final tool name.
        candidates: dict[str, tuple[Backend, dict[str, Any]]] = {}
        for backend in self.backends:
            if backend.error:
                continue
            for tool in backend.tools:
                if tool["name"] in backend.spec.deny:
                    continue
                name = backend.spec.prefix + tool["name"]
                if name == LIST_TOOL or name in candidates:
                    backend.error = f"duplicate tool name {name!r}; check tool names and prefixes"
                    if name in candidates:
                        candidates[name][0].error = backend.error
                else:
                    candidates[name] = (backend, tool)
        for backend in self.backends:
            if backend.error:
                backend.stop()
        for name, (backend, tool) in candidates.items():
            if backend.error:
                continue
            routes[name] = (backend, tool["name"])
            exposed = dict(tool)
            exposed["name"] = name
            exposed["description"] = f"[{backend.spec.vendor} · {backend.spec.software or backend.spec.name}] " + str(tool.get("description", ""))
            if backend.spec.vendor == "omron" and tool["name"] == omron_coils.COMMIT_TOOL:
                exposed["description"] += omron_coils.COMMIT_NOTE
            tools.append(exposed)
        self._routes, self._tools = routes, tools

    # -- MCP methods -----------------------------------------------------
    def list_tools(self) -> dict[str, Any]:
        return {"tools": self._tools}

    def backend_status(self) -> dict[str, Any]:
        rows = []
        for backend in self.backends:
            exposed = sum(1 for _, (owner, _) in self._routes.items() if owner is backend)
            rows.append({
                "name": backend.spec.name,
                "vendor": backend.spec.vendor,
                "software": backend.spec.software,
                "prefix": backend.spec.prefix,
                "status": "error" if backend.error else ("running" if backend.running else "stopped"),
                "error": backend.error,
                "server_info": backend.server_info,
                "tools_exposed": exposed,
                "tools_denied": sorted(backend.spec.deny & {t["name"] for t in backend.tools}),
                "stderr_tail": backend.stderr_tail()[-5:] if backend.error else [],
            })
        return {"backends": rows}

    def call_tool(self, params: dict[str, Any], *, reply: PendingReply | None = None) -> dict[str, Any]:
        name = params.get("name")
        arguments = params.get("arguments", {})
        if not isinstance(name, str) or not name or not isinstance(arguments, dict):
            raise BackendRPCError({"code": -32602, "message": "expected a tool name and object arguments"})
        if name == LIST_TOOL:
            return _text_result(self.backend_status())
        route = self._routes.get(name)
        if route is None:
            return _text_result({"error": f"unknown tool {name!r}; call {LIST_TOOL}"}, is_error=True)
        backend, original = route
        if original in backend.spec.proxy_tools:
            inner = arguments.get("name")
            if not isinstance(inner, str) or not inner:
                raise BackendRPCError({"code": -32602, "message": "expected an inner tool name"})
            normalized = inner.strip().casefold()
            if (any(normalized == tool.casefold() for tool in backend.spec.deny)
                    or any(normalized == tool.casefold() for tool in backend.spec.proxy_tools)):
                return _text_result({"error": f"{inner!r} is not exposed through multi-plc-agent"}, is_error=True)
        try:
            if backend.spec.vendor == "omron" and original in omron_coils.EDIT_TOOLS:
                with self._omron_edits[backend.spec.name]:
                    if original == omron_coils.COMMIT_TOOL and (refusal := _omron_refusal(backend)):
                        return _text_result(refusal, is_error=True)
                    return backend.request("tools/call", {"name": original, "arguments": arguments}, reply=reply)
            return backend.request("tools/call", {"name": original, "arguments": arguments}, reply=reply)
        except BackendRPCError:
            raise
        except BackendError as error:
            return _text_result({"error": str(error), "backend": backend.spec.name,
                                 "stderr_tail": backend.stderr_tail()[-5:]}, is_error=True)


def _omron_refusal(backend: Backend) -> dict[str, Any] | None:
    try:
        errors = omron_coils.check_project(backend)
    except BackendError as error:
        return {"error": f"not saved: the duplicate-coil check could not read the project: {error}", "saved": False}
    if errors:
        return {"error": f"not saved: {len(errors)} duplicate coil(s)", "errors": errors, "saved": False}
    return None


def _text_result(payload: Any, is_error: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, default=str)}]}
    if is_error:
        result["isError"] = True
    return result


class StdioServer:
    """Line-delimited JSON-RPC over stdin/stdout, one thread per tool call."""

    def __init__(self, router: Router, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout):
        self.router = router
        self.stdin = stdin
        self.stdout = stdout
        self._write_lock = threading.Lock()
        self._calls_lock = threading.Lock()
        self._calls: dict[str | int, PendingReply] = {}
        self._started = False

    def write(self, message: dict[str, Any]) -> None:
        with self._write_lock:
            self.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
            self.stdout.flush()

    def _cancel(self, params: Any) -> None:
        if not isinstance(params, dict):
            return
        key = params.get("requestId")
        reason = params.get("reason", "Client cancelled")
        if type(key) not in (str, int) or not isinstance(reason, str):
            return
        with self._calls_lock:
            reply = self._calls.get(key)
            if reply is not None:
                reply.cancel(reason)

    def serve(self) -> None:
        workers: list[threading.Thread] = []
        try:
            for line in self.stdin:
                line = line.strip()
                if not line:
                    continue
                try:
                    message = json.loads(line)
                except ValueError:
                    self.write({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}})
                    continue
                if (not isinstance(message, dict) or message.get("jsonrpc") != "2.0"
                        or not isinstance(message.get("method"), str)
                        or ("id" in message and type(message["id"]) not in (str, int))):
                    self.write({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}})
                    continue
                if "id" not in message:
                    if message["method"] == "notifications/cancelled":
                        self._cancel(message.get("params"))
                    continue
                if message["method"] == "tools/call":
                    key = message["id"]
                    with self._calls_lock:
                        if key in self._calls:
                            self.write({"jsonrpc": "2.0", "id": key,
                                        "error": {"code": -32600, "message": "duplicate in-flight request ID"}})
                            continue
                        reply = PendingReply()
                        self._calls[key] = reply
                    worker = threading.Thread(target=self._handle, args=(message, reply), daemon=True)
                    worker.start()
                    workers = [w for w in workers if w.is_alive()] + [worker]
                else:
                    self._handle(message)
            # stdin closed: let in-flight calls reply before backends stop.
            for worker in workers:
                worker.join()
        finally:
            self.router.stop()

    def _handle(self, message: dict[str, Any], reply: PendingReply | None = None) -> None:
        request_id = message["id"]
        response: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id}
        method = message.get("method")
        params = message.get("params", {})
        try:
            if not isinstance(params, dict):
                raise BackendRPCError({"code": -32602, "message": "expected object params"})
            if method == "initialize":
                if not self._started:
                    self.router.start({"name": "multi-plc-agent", "version": __version__})
                    self._started = True
                result: dict[str, Any] = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "multi-plc-agent", "version": __version__},
                    "instructions": INSTRUCTIONS,
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = self.router.list_tools()
            elif method == "tools/call":
                result = self.router.call_tool(params, reply=reply)
            else:
                raise BackendRPCError({"code": -32601, "message": f"method not found: {method}"})
            response["result"] = result
        except BackendRPCError as error:
            response["error"] = error.rpc_error
        except Exception as error:  # report, never crash the stdio loop
            response["error"] = {"code": -32603, "message": f"{type(error).__name__}: {error}"}
        if reply is not None:
            with self._calls_lock:
                del self._calls[request_id]
                if reply.cancel_reason is not None:
                    return
        self.write(response)
