"""Stdio JSON-RPC client for one vendor MCP server."""
from __future__ import annotations

import collections
import json
import os
import re
import subprocess
import threading
from dataclasses import dataclass, field
from time import monotonic
from typing import Any


class BackendError(RuntimeError):
    """The backend could not be started or did not answer a request."""


@dataclass(frozen=True)
class BackendSpec:
    name: str
    prefix: str
    vendor: str
    software: str
    command: str
    args: tuple[str, ...] = ()
    cwd: str | None = None
    env: dict[str, str] = field(default_factory=dict)
    deny: frozenset[str] = frozenset()
    # Tools that dispatch to another tool named in arguments["name"]
    # (for example TIA's CallTool). The inner name is checked against deny.
    proxy_tools: frozenset[str] = frozenset()
    timeout_s: float = 600.0
    start_timeout_s: float = 180.0


class PendingReply:
    """Shared by the client request and its backend request, whose IDs differ."""

    def __init__(self) -> None:
        self.ready = threading.Event()
        self.message: dict[str, Any] | None = None
        self.cancel_reason: str | None = None

    def deliver(self, message: dict[str, Any] | None) -> None:
        self.message = message
        self.ready.set()

    def cancel(self, reason: str) -> None:
        if not self.ready.is_set():
            self.cancel_reason = reason
            self.ready.set()


class Backend:
    """One child MCP server reached over stdio.

    Requests may be issued from several threads; responses are matched by id.
    Requests the child sends to us are answered (ping) or refused, so the
    child never waits on a reply that will not come.
    """

    def __init__(self, spec: BackendSpec):
        self.spec = spec
        self.tools: list[dict[str, Any]] = []
        self.server_info: dict[str, Any] | None = None
        self.error: str | None = None
        self._process: subprocess.Popen[bytes] | None = None
        self._pending: dict[int, PendingReply] = {}
        self._closed = False
        self._lock = threading.Lock()
        self._write_lock = threading.Lock()
        self._next_id = 0
        self._stderr: collections.deque[str] = collections.deque(maxlen=40)

    @property
    def running(self) -> bool:
        return not self._closed and self._process is not None and self._process.poll() is None

    def stderr_tail(self) -> list[str]:
        return list(self._stderr)

    def start(self, protocol_version: str, client_info: dict[str, Any]) -> None:
        deadline = monotonic() + self.spec.start_timeout_s

        def remaining() -> float:
            seconds = deadline - monotonic()
            if seconds <= 0:
                raise BackendError(f"{self.spec.name}: startup timed out")
            return seconds

        env = {**os.environ, **self.spec.env}
        try:
            self._process = subprocess.Popen(
                [self.spec.command, *self.spec.args],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=self.spec.cwd or None,
                env=env,
            )
        except (OSError, ValueError) as error:
            raise BackendError(f"cannot start {self.spec.command}: {error}") from error
        self._closed = False
        threading.Thread(target=self._read_stdout, args=(self._process,), daemon=True).start()
        threading.Thread(target=self._read_stderr, args=(self._process,), daemon=True).start()
        result = self.request(
            "initialize",
            {"protocolVersion": protocol_version, "capabilities": {}, "clientInfo": client_info},
            timeout=remaining(),
        )
        if result.get("protocolVersion") != protocol_version:
            raise BackendError(f"initialize: backend did not negotiate MCP {protocol_version}")
        info, capabilities = result.get("serverInfo"), result.get("capabilities")
        if not isinstance(info, dict) or not all(isinstance(info.get(k), str) for k in ("name", "version")):
            raise BackendError("initialize: invalid serverInfo")
        if not isinstance(capabilities, dict) or not isinstance(capabilities.get("tools"), dict):
            raise BackendError("initialize: missing tools capability")
        self.server_info = info
        self.notify("notifications/initialized")
        tools: list[dict[str, Any]] = []
        cursors: set[str] = set()
        params = {}
        while True:
            page = self.request("tools/list", params, timeout=remaining())
            if not isinstance(page.get("tools"), list):
                raise BackendError("tools/list: expected a tools array")
            for tool in page["tools"]:
                if not isinstance(tool, dict) or not isinstance(tool.get("name"), str) or not tool["name"]:
                    raise BackendError("tools/list: invalid tool name")
                schema = tool.get("inputSchema")
                if not isinstance(schema, dict) or schema.get("type") != "object":
                    raise BackendError(f"tools/list: invalid inputSchema for {tool['name']!r}")
                tools.append(tool)
            if "nextCursor" not in page:
                break
            cursor = page["nextCursor"]
            if not isinstance(cursor, str) or cursor in cursors:
                raise BackendError("tools/list: invalid or repeated nextCursor")
            cursors.add(cursor)
            params = {"cursor": cursor}
        self.tools = tools

    def stop(self) -> None:
        process, self._process = self._process, None
        if process is None:
            return
        try:
            process.stdin.close()
        except OSError:
            pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        self._send(message)

    def request(self, method: str, params: dict[str, Any], timeout: float | None = None,
                *, reply: PendingReply | None = None) -> dict[str, Any]:
        """Return the result object; raise BackendError on transport failure.

        A JSON-RPC error from the child is raised as BackendRPCError so the
        router can pass the original code and message through.
        """
        with self._lock:
            if self._closed:
                raise BackendError(f"{self.spec.name}: server output closed")
            self._next_id += 1
            request_id = self._next_id
            if reply is None:
                reply = PendingReply()
            self._pending[request_id] = reply
        try:
            self._send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}, reply=reply)
            ready = reply.ready.wait(timeout if timeout is not None else self.spec.timeout_s)
        finally:
            with self._lock:
                pending = self._pending.pop(request_id, None)
        if not ready or reply.cancel_reason is not None:
            if pending is not None and method != "initialize":
                reason = reply.cancel_reason if reply.cancel_reason is not None else "Request timed out"
                try:
                    self.notify("notifications/cancelled", {"requestId": request_id, "reason": reason})
                except BackendError:
                    pass  # The transport may already be closed. Never retry the operation.
            if reply.cancel_reason is not None:
                raise BackendError(f"{self.spec.name}: {method} cancelled")
            raise BackendError(f"{self.spec.name}: {method} timed out; completion unknown, check before retrying")
        message = reply.message
        if message is None:
            raise BackendError(f"{self.spec.name}: server exited during {method}")
        if message.get("jsonrpc") != "2.0" or ("error" in message) == ("result" in message):
            raise BackendError(f"{method}: invalid JSON-RPC response")
        if "error" in message:
            error = message["error"]
            if not isinstance(error, dict) or type(error.get("code")) is not int or not isinstance(error.get("message"), str):
                raise BackendError(f"{method}: invalid JSON-RPC error")
            raise BackendRPCError(error)
        result = message["result"]
        if not isinstance(result, dict):
            raise BackendError(f"{method}: expected a result object")
        if method == "tools/call" and (not isinstance(result.get("content"), list)
                                       or not isinstance(result.get("isError", False), bool)):
            raise BackendError("tools/call: invalid content or isError")
        return result

    def _send(self, message: dict[str, Any], *, reply: PendingReply | None = None) -> None:
        process = self._process
        if process is None or process.poll() is not None:
            raise BackendError(f"{self.spec.name}: server is not running")
        data = (json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8")
        with self._write_lock:
            if reply is not None and reply.cancel_reason is not None:
                raise BackendError(f"{self.spec.name}: cancelled before dispatch")
            try:
                process.stdin.write(data)
                process.stdin.flush()
            except (OSError, ValueError) as error:
                raise BackendError(f"{self.spec.name}: write failed: {error}") from error

    def _read_stdout(self, process: subprocess.Popen[bytes]) -> None:
        try:
            self._receive(process)
        finally:
            with self._lock:
                self._closed = True
                for waiter in self._pending.values():
                    waiter.deliver(None)
                self._pending.clear()

    def _receive(self, process: subprocess.Popen[bytes]) -> None:
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except ValueError:
                self._stderr.append("non-JSON stdout: " + line[:200].decode("utf-8", "replace"))
                continue
            if not isinstance(message, dict):
                continue
            request_id = message.get("id")
            if "method" in message:
                if type(request_id) in (str, int):
                    self._answer_child_request(message)
                continue  # notifications from the child are not forwarded
            if type(request_id) is not int:
                continue
            with self._lock:
                waiter = self._pending.pop(request_id, None)
            if waiter is not None:
                waiter.deliver(message)

    def _answer_child_request(self, message: dict[str, Any]) -> None:
        if message["method"] == "ping":
            reply: dict[str, Any] = {"jsonrpc": "2.0", "id": message["id"], "result": {}}
        else:
            reply = {"jsonrpc": "2.0", "id": message["id"],
                     "error": {"code": -32601, "message": "multi-plc-agent does not serve client requests"}}
        try:
            self._send(reply)
        except BackendError:
            pass

    def _read_stderr(self, process: subprocess.Popen[bytes]) -> None:
        for line in process.stderr:
            text = line.decode("utf-8", "replace").rstrip()
            if text:
                self._stderr.append(text)


def local_path(path: str) -> str:
    """Path of a backend's file as the router can open it (Windows backend, router in WSL)."""
    if os.name == "posix" and (drive := re.match(r"([A-Za-z]):[\\/]", path)):
        return f"/mnt/{drive[1].lower()}/" + path[3:].replace("\\", "/")
    return path


def backend_path(spec: BackendSpec, path: str) -> str:
    """Path of a router's file as the backend can open it."""
    if os.name == "posix" and spec.command.lower().endswith(".exe"):
        return subprocess.run(["wslpath", "-w", path], capture_output=True, text=True, check=True).stdout.strip()
    return path


class BackendRPCError(BackendError):
    def __init__(self, error: dict[str, Any]):
        super().__init__(error.get("message", "backend error"))
        self.rpc_error = error
