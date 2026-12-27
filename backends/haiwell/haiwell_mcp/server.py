"""MCP stdio server for Haiwell Happy (Haiwell PLC C/T/N/H series).

Offline only. Import MainLD into a fresh AT16S0T/P project or use the editor
shortcuts on an explicitly selected project copy.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any

from . import __version__, hwb
from .ladder import expected_il, il_text, parse_il, plan, validate

PROTOCOL_VERSION = "2025-06-18"
GUI_SCRIPT = Path(__file__).with_name("haiwell_gui.py")
TEMPLATES = Path(__file__).with_name("templates")

RUNG_SCHEMA = {
    "type": "object",
    "properties": {
        "comment": {"type": "string"},
        "elements": {"type": "array", "items": {"type": "object"}},
    },
    "required": ["elements"],
}
LADDER_PROPS = {
    "method": {"type": "string", "enum": ["keys", "hwb"], "default": "keys",
               "description": "hwb creates a fresh AT16S0T/P project via Import; keys edits an existing copy."},
    "rungs": {"type": "array", "items": RUNG_SCHEMA},
    "aliases": {"type": "object", "additionalProperties": {"type": "string"},
                "description": "Component comment per address, e.g. {\"X0\": \"Start PB\"}"},
}

INSTRUCTIONS = (
    "Haiwell addresses: inputs X0.., outputs Y0.., internal relays M0.., timers T0.., counters C0... "
    "Rung elements: contacts {kind: NO|NC, args: [addr], note?}, parallel {branch: [[contact], [contact, ...], ...]} "
    "then exactly one output: OUT [coil], SET [bit], RST [target], TON [Tn, ticks], CTU [Cn, preset]. "
    "Write each address from one rung only: a second OUT, TON or CTU, or OUT mixed with SET/RST, is rejected. "
    "Pass the same method to validate and write_ladder. method=hwb: new path only, no new_project, "
    "AT16S0T/P, two branch levels, 16 IL operations per rung, TON time_base 10ms/100ms/1s (default 1s). "
    "Saves, reopens, compares and compiles. Default keys: existing copy, overwrite=true, single-contact "
    "first leg, no nesting, TON 1s; then call compile. Close Happy and leave the keyboard and mouse idle."
)


def _tools() -> list[dict[str, Any]]:
    def schema(props, required=()):
        return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}
    return [
        {"name": "list_templates", "description": "Project templates (CPU models) new_project can copy.",
         "inputSchema": schema({})},
        {"name": "new_project", "description": "Create a .gpc project from a template (one empty LD block MainLD). Refuses to overwrite.",
         "inputSchema": schema({"path": {"type": "string"}, "template": {"type": "string"}}, ["path"])},
        {"name": "validate", "description": "Check rungs for the selected writing method, including duplicate coils, and return expected IL. Writes nothing.",
         "inputSchema": schema(LADDER_PROPS, ["rungs"])},
        {"name": "write_ladder", "description": "hwb: create a new .gpc only after saved IL and compile checks. keys: replace the first block of an existing .gpc with overwrite=true; keep .bak.",
         "inputSchema": schema({**LADDER_PROPS, "path": {"type": "string"},
                                "overwrite": {"type": "boolean", "default": False}}, ["path", "rungs"])},
        {"name": "export_il", "description": "Open a .gpc in Haiwell Happy and return its program as IL text (Tools > Convert program to IL).",
         "inputSchema": schema({"path": {"type": "string"}}, ["path"])},
        {"name": "compile", "description": "Open a .gpc in Haiwell Happy and run Debug > Compile. Returns error/warning counts and messages.",
         "inputSchema": schema({"path": {"type": "string"}}, ["path"])},
    ]


class Server:
    def __init__(self, gui_python: str | None, exe: str | None, allow_write: bool, workspace: Path | None = None):
        self.workspace = workspace.resolve(strict=True) if workspace else None
        self.gui_python = gui_python
        self.exe = exe
        self.allow_write = allow_write
        self._gui_lock = threading.Lock()

    def _gui(self, job: dict[str, Any]) -> dict[str, Any]:
        if not self.gui_python:
            raise RuntimeError("this tool needs --gui-python (Windows Python with pywinauto and pywin32)")
        if self.exe:
            job["exe"] = self.exe
        fd, job_path = tempfile.mkstemp(suffix=".json", prefix="haiwell_job_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(job, f)
        try:
            with self._gui_lock:
                done = subprocess.run([self.gui_python, "-X", "utf8", _win_path(str(GUI_SCRIPT)), _win_path(job_path)],
                                      capture_output=True, text=True, encoding="utf-8", timeout=900)
        finally:
            os.unlink(job_path)
        lines = [line for line in done.stdout.splitlines() if line.startswith("{")]
        if not lines:
            return {"ok": False, "error": "GUI driver printed no result", "stderr": done.stderr[-800:]}
        return json.loads(lines[-1])

    def _project(self, path: str, write: bool = False) -> Path:
        if write and not self.allow_write:
            raise PermissionError("writing is disabled; start the server with --allow-write")
        p = Path(path)
        if p.suffix.lower() != ".gpc" or ":" in p.name:
            raise ValueError("expected a regular .gpc path")
        if self.workspace and not p.is_absolute():
            p = self.workspace / p
        if p.is_symlink():
            raise ValueError("project must not be a symlink")
        p = p.resolve()
        if self.workspace and not p.is_relative_to(self.workspace):
            raise PermissionError("project outside --workspace")
        return p

    def _import_block(self, path: Path, rungs: list[dict], aliases: dict[str, str]) -> dict:
        if not self.workspace:
            raise PermissionError("method=hwb requires an explicit --workspace directory")
        if path.exists():
            raise FileExistsError("method=hwb creates a new project; choose a new path")
        data = hwb.encode(rungs)
        notes = hwb.components(rungs, aliases)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="happy-", dir=path.parent) as tmp:
            root = Path(tmp)
            project = root / "draft.gpc"
            shutil.copyfile(TEMPLATES / "empty" / "AT16S0T.gpc", project)
            (root / "MainLD.hwb").write_bytes(data)
            if notes:
                (root / "components.csv").write_bytes(hwb.comment_csv(notes))
            job = {"path": _win_path(str(project)), "comments": bool(notes)}
            result = {"method": "hwb", "project": str(path), "ok": False, "written": False,
                      "rungs": len(rungs), "aliases_not_used_in_ladder": sorted(aliases.keys() - notes.keys())}
            for phase in ("import", "verify"):
                reply = self._gui({**job, "op": phase})
                if not reply.get("ok"):
                    return {**result, "phase": phase, "diagnostic": reply}
            text = reply["il"]
            saved = (root / "saved.hwb").read_bytes()
            # Happy rewrites editor state in header bytes 43..79, not the LD payload.
            block_matches = saved[:43] == data[:43] and saved[80:] == data[80:]
            notes_match = True
            if notes:
                rows = (root / "saved.csv").read_text("ascii").splitlines()
                notes_match = sorted(rows) == sorted(f"{a},{s}" for a, s in notes.items())
            result.update(il_matches=hwb.matches(text, rungs), block_matches=block_matches,
                          components_match=notes_match, il=il_text(parse_il(text)),
                          error_count=reply.get("error_count"), warning_count=reply.get("warning_count"),
                          summary=reply.get("summary"))
            if not (result["il_matches"] and block_matches and notes_match and result["error_count"] == 0
                    and result["warning_count"] is not None):
                return {**result, "expected_il": il_text(expected_il(rungs)), "error": "saved verification failed"}
            # Same-volume link publishes atomically and cannot replace a racing creator.
            os.link(project, path)
            return {**result, "ok": True, "written": True}

    def call(self, name: str, args: dict[str, Any]) -> Any:
        if name == "list_templates":
            return {"templates": sorted(p.stem for p in TEMPLATES.glob("*.gpc")),
                    "note": "Other CPUs: create the project in Haiwell Happy (File > New) and pass its path."}
        if name == "new_project":
            dest = self._project(args["path"], write=True)
            if args.get("template", "AT16S0T") != "AT16S0T":
                raise FileNotFoundError("unknown template; call list_templates")
            template = TEMPLATES / "AT16S0T.gpc"
            if dest.exists():
                raise FileExistsError(f"{dest} exists")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as output:
                output.write(template.read_bytes())
            return {"ok": True, "path": str(dest.resolve()), "template": template.stem, "block": "MainLD"}
        rungs, aliases = args.get("rungs", []), args.get("aliases", {})
        method = args.get("method", "keys")
        if name == "validate":
            findings = validate(rungs, aliases, method)
            ok = not findings
            return {"ok": ok, "findings": [f.to_json() for f in findings],
                    "expected_il": il_text(expected_il(rungs)) if ok else None}
        if name == "write_ladder":
            path = self._project(args["path"], write=True)
            findings = validate(rungs, aliases, method)
            if findings:
                return {"ok": False, "written": False, "findings": [f.to_json() for f in findings]}
            if method == "hwb":
                return self._import_block(path, rungs, aliases or {})
            if args.get("overwrite") is not True:
                raise PermissionError("keys replaces the first block; explicitly set overwrite=true on a copy")
            if not path.is_file():
                raise FileNotFoundError(f"{path} does not exist; use new_project first")
            keyplan = plan(rungs, aliases)
            backup = str(path) + ".bak"
            with path.open("rb") as src, open(backup, "xb") as dest:
                shutil.copyfileobj(src, dest)
            result = self._gui({"op": "write", "path": _win_path(str(path.resolve())), "steps": keyplan["steps"]})
            if "il" in result:
                block = result.get("block", "PGB:MainLD").removeprefix("PGB:")
                got, want = parse_il(result.pop("il"), block), expected_il(rungs)
                result["il_matches"] = got == want
                result["il"] = il_text(got)
                if got != want:
                    result["ok"] = False
                    result["expected_il"] = il_text(want)
            result.update({"backup": backup, "rungs": len(rungs),
                           "aliases_not_used_in_ladder": sorted(keyplan["unapplied_aliases"])})
            return result
        if name in ("export_il", "compile"):
            return self._gui({"op": name, "path": _win_path(str(self._project(args["path"])))})
        raise KeyError(f"unknown tool {name!r}")


def _win_path(path: str) -> str:
    """WSL /mnt/<d>/... -> D:\\...; Windows paths pass through."""
    if path.startswith("/mnt/") and len(path) > 6 and path[6] == "/":
        return f"{path[5].upper()}:\\" + path[7:].replace("/", "\\")
    if path.startswith("/") and os.name != "nt":
        return subprocess.check_output(["wslpath", "-w", path], text=True).strip()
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
                "serverInfo": {"name": "haiwell-mcp", "version": __version__},
                "instructions": INSTRUCTIONS}})
        elif method == "ping":
            write({"jsonrpc": "2.0", "id": rid, "result": {}})
        elif method == "tools/list":
            write({"jsonrpc": "2.0", "id": rid, "result": {"tools": _tools()}})
        elif method == "tools/call":
            try:
                payload = server.call(params.get("name"), params.get("arguments") or {})
                write({"jsonrpc": "2.0", "id": rid, "result": _result(payload)})
            except Exception as error:
                write({"jsonrpc": "2.0", "id": rid, "result": _result({"error": f"{type(error).__name__}: {error}"}, True)})
        else:
            write({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="haiwell-mcp", description=__doc__.splitlines()[0])
    parser.add_argument("--allow-write", action="store_true", help="enable new_project and write_ladder")
    parser.add_argument("--workspace", type=Path, help="Restrict projects to this existing directory; required for hwb")
    parser.add_argument("--gui-python", default=os.environ.get("HAIWELL_GUI_PYTHON"),
                        help="Windows python.exe with pywinauto and pywin32")
    parser.add_argument("--haiwell-exe", default=os.environ.get("HAIWELL_EXE"))
    args = parser.parse_args(argv)
    serve(Server(args.gui_python, args.haiwell_exe, args.allow_write, args.workspace))
    return 0


if __name__ == "__main__":
    sys.exit(main())
