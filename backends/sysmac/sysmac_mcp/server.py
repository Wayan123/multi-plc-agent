"""MCP stdio server for Omron Sysmac Studio 1.47 (NJ/NX ladder through IEC 61131-10 XML).

write_program imports IEC 61131-10 ladder into a session-owned project, assigns the program
to PrimaryTask, builds, saves and reopens to verify the native assignment and stored ladder.
Nothing is transferred to a Controller.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any

from . import __version__
from .ladder import OUTPUTS, TYPES, expected_logic, parse_listing, to_iec_xml, validate

PROTOCOL_VERSION = "2025-06-18"
GUI_SCRIPT = Path(__file__).with_name("sysmac_gui.py")
DEVICES = ["NX1P2-1040DT", "NX1P2-1140DT", "NX1P2-9024DT", "NX102-9000", "NJ501-1500", "NJ101-1000"]

VAR_SCHEMA = {"type": "object", "properties": {
    "name": {"type": "string"}, "type": {"type": "string", "enum": list(TYPES)}, "comment": {"type": "string"}},
    "required": ["name"]}
RUNG_SCHEMA = {"type": "object", "properties": {
    "comment": {"type": "string"}, "elements": {"type": "array", "items": {"type": "object"}}}, "required": ["elements"]}
LADDER_PROPS = {
    "program": {"type": "string", "default": "AgentProgram", "description": "Program POU name"},
    "variables": {"type": "array", "items": VAR_SCHEMA},
    "rungs": {"type": "array", "items": RUNG_SCHEMA},
}

INSTRUCTIONS = (
    "Sysmac Studio ladder uses named variables. Declare every BOOL in variables (program-local). Rung elements: "
    "contacts {kind: NO|NC, args: [name]}, parallel {branch: [[...],[...]]} (nesting allowed), then one output: "
    "OUT/SET/RST [bool], TON/TOF/TP [instance, T#3s], CTU [instance, PV, reset_bool]. Instances are declared "
    "automatically; contacts read them as <instance>.Q. Write each variable or instance from one rung only: a second "
    "OUT, timer or CTU, or OUT mixed with SET/RST, is rejected. Call sysmac_validate, then sysmac_write_program (imports "
    "into a new session-owned project, assigns PrimaryTask and verifies after reopen), sysmac_build to "
    "re-check, sysmac_read_program for read-back. Map variables to I/O ports in Sysmac Studio's I/O Map yourself; "
    "nothing is transferred to a Controller. Uses the desktop: one call at a time."
)


def _tools() -> list[dict[str, Any]]:
    def schema(props, required=()):
        return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}
    return [
        {"name": "list_devices", "description": "Controller models write_program can create a new project for.",
         "inputSchema": schema({})},
        {"name": "validate", "description": "Check variables and rungs, including duplicate coils, and return the IEC 61131-10 XML and expected logic. Writes nothing.",
         "inputSchema": schema(LADDER_PROPS, ["rungs"])},
        {"name": "write_program", "description": "Start with Sysmac closed. Import LD into a new or same-session project, assign PrimaryTask (Run), build and verify after reopen. Replacing an existing POU requires overwrite and creates a backup.",
         "inputSchema": schema({**LADDER_PROPS, "device": {"type": "string", "enum": DEVICES, "default": "NX1P2-1040DT"},
                                "project_name": {"type": "string", "minLength": 1},
                                "overwrite": {"type": "boolean", "default": False},
                                "xml_path": {"type": "string", "description": "optional: keep the generated XML here"}}, ["rungs"])},
        {"name": "build", "description": "Run Check All Programs and Build Controller in the session-owned project. Returns compiler counts and messages, not scheduling evidence.",
         "inputSchema": schema({})},
        {"name": "read_program", "description": "Read saved ladder and PrimaryTask startup assignment in the session-owned project, without saving.",
         "inputSchema": schema({"program": {"type": "string"}, "include_listing": {"type": "boolean", "default": False}}, ["program"])},
    ]


class Server:
    def __init__(self, gui_python: str | None, sysmac_exe: str | None, allow_write: bool):
        self.gui_python = gui_python
        self.sysmac_exe = sysmac_exe
        self.allow_write = allow_write
        self._lock = threading.Lock()
        self._session: dict[str, Any] | None = None

    def _gui(self, job: dict[str, Any], timeout: int = 900) -> dict[str, Any]:
        if not self.gui_python:
            raise RuntimeError("this tool needs --gui-python (Windows Python with pywinauto + pywin32)")
        if self.sysmac_exe:
            job = {**job, "exe": self.sysmac_exe}
        with self._lock, tempfile.TemporaryDirectory(prefix="sysmac_job_") as tmp:
            if self._session is None and job["op"] != "import":
                raise RuntimeError("No project created by this Sysmac session")
            job_path = Path(tmp) / "job.json"
            job_path.write_text(json.dumps({**job, "session": self._session}), encoding="utf-8")
            done = subprocess.run([self.gui_python, "-X", "utf8", _win(str(GUI_SCRIPT)), _win(str(job_path))],
                                  capture_output=True, encoding="utf-8", timeout=timeout)
            lines = [line for line in done.stdout.splitlines() if line.startswith("{")]
            if not lines:
                return {"ok": False, "error": "GUI driver printed no result", "stderr": done.stderr[-800:]}
            result = json.loads(lines[-1])
            if "session" in result:
                self._session = result.pop("session")
            return result

    def call(self, name: str, args: dict[str, Any]) -> Any:
        if name == "list_devices":
            return {"devices": DEVICES}
        program = args.get("program") or "AgentProgram"
        variables, rungs = args.get("variables") or [], args.get("rungs") or []
        if name == "validate":
            findings = validate(program, variables, rungs)
            ok = not findings
            return {"ok": ok, "findings": [f.to_json() for f in findings],
                    "expected_logic": expected_logic(rungs) if ok else None,
                    "iec_xml": to_iec_xml(program, variables, rungs) if ok else None}
        if name == "write_program":
            if not self.allow_write:
                raise PermissionError("writing is disabled; start the server with --allow-write")
            findings = validate(program, variables, rungs)
            if findings:
                return {"ok": False, "written": False, "findings": [f.to_json() for f in findings]}
            device = args.get("device") or "NX1P2-1040DT"
            if device not in DEVICES:
                raise ValueError("Unsupported Sysmac CPU model")
            xml = to_iec_xml(program, variables, rungs, model=device)
            if args.get("xml_path"):
                xml_path, keep = Path(args["xml_path"]), True
            else:
                fd, tmp = tempfile.mkstemp(suffix=".xml", prefix="sysmac_pou_")
                os.close(fd)
                xml_path, keep = Path(tmp), False
            xml_path.write_text(xml, encoding="utf-8")
            try:
                result = self._gui({"op": "import", "xml": _win(str(xml_path)), "program": program, "device": device,
                                    "project_name": args.get("project_name"),
                                    "overwrite": args.get("overwrite") is True})
            finally:
                if not keep:
                    xml_path.unlink(missing_ok=True)
            return _verify(result, program, rungs)
        if name == "build":
            return self._gui({"op": "build"})
        if name == "read_program":
            result = self._gui({"op": "read", "program": args["program"]})
            if result.get("sections"):
                result["logic"] = [r for s in result["sections"] for r in parse_listing(s["listing"])]
                if not args.get("include_listing"):
                    result["sections"] = [s["name"] for s in result["sections"]]
            return result
        raise KeyError(f"unknown tool {name!r}")


def _verify(result: dict[str, Any], program: str, rungs: list[dict[str, Any]]) -> dict[str, Any]:
    sections = result.pop("sections", None)
    result.pop("variables_text", None)
    result["rungs"] = len(rungs)
    if not result.get("imported"):
        result["ok"] = False
        return result
    if not sections:
        result["ok"] = False
        result.setdefault("error", f"program {program!r} was imported but its stored ladder was not found")
        return result
    got = [r for s in sections for r in parse_listing(s["listing"])]
    want = expected_logic(rungs)
    result["logic_matches"] = got == want
    build = result.get("build", {})
    result["ok"] = bool(result.get("ok") and build.get("ok") and build.get("errors") == 0
                        and result.get("saved_closed_reopened") and result.get("task_bound") and got == want)
    if got != want:
        result["logic"], result["expected_logic"] = got, want
        result["error"] = "Saved ladder differs from the requested program"
    elif not result.get("task_bound"):
        result.setdefault("error", "Expected one PrimaryTask assignment with initial status Run")
    elif not result.get("saved_closed_reopened"):
        result.setdefault("error", "Project reopen was not verified")
    return result


def _win(path: str) -> str:
    """WSL path -> Windows path for the Windows-side GUI driver; Windows paths pass through."""
    if path.startswith("/mnt/") and len(path) > 6 and path[6] == "/":
        return f"{path[5].upper()}:\\" + path[7:].replace("/", "\\")
    if path.startswith("/"):
        try:
            return subprocess.run(["wslpath", "-w", path], capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return path
    return path


def _result(payload: Any, is_error: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}]}
    if is_error:
        out["isError"] = True
    return out


def serve(server: Server) -> None:
    stdin = open(sys.stdin.fileno(), encoding="utf-8", closefd=False)
    write_lock = threading.Lock()

    def write(message: dict[str, Any]) -> None:
        with write_lock:
            sys.stdout.buffer.write((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))
            sys.stdout.buffer.flush()

    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError:
            write({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}})
            continue
        if "id" not in message:
            continue
        method, params, rid = message.get("method"), message.get("params") or {}, message["id"]
        if method == "initialize":
            write({"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "sysmac-mcp", "version": __version__},
                "instructions": INSTRUCTIONS}})
        elif method == "ping":
            write({"jsonrpc": "2.0", "id": rid, "result": {}})
        elif method == "tools/list":
            write({"jsonrpc": "2.0", "id": rid, "result": {"tools": _tools()}})
        elif method == "tools/call":
            try:
                payload = server.call(params.get("name"), params.get("arguments") or {})
                write({"jsonrpc": "2.0", "id": rid, "result": _result(payload, payload.get("ok") is False)})
            except Exception as error:
                write({"jsonrpc": "2.0", "id": rid, "result": _result({"error": f"{type(error).__name__}: {error}"}, True)})
        else:
            write({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sysmac-mcp", description=__doc__.splitlines()[0])
    parser.add_argument("--allow-write", action="store_true", help="enable write_program")
    parser.add_argument("--gui-python", default=os.environ.get("SYSMAC_GUI_PYTHON"),
                        help="Windows python.exe with pywinauto + pywin32")
    parser.add_argument("--sysmac-exe", default=os.environ.get("SYSMAC_EXE"))
    args = parser.parse_args(argv)
    serve(Server(args.gui_python, args.sysmac_exe, args.allow_write))
    return 0


if __name__ == "__main__":
    sys.exit(main())
