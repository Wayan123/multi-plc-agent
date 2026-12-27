"""MCP stdio server for Delta WPLSoft 2.52 (DVP-ES2/SS2 series).

write_ladder turns rung JSON into DVP instruction list, encodes it into the
.dvp program area directly (the area is a word stream XOR-ed with a per-file
key byte, see dvp.py), then opens the project in its own WPLSoft process to
run the grammar check (Compiler > Instruction => Ladder and Ladder =>
Instruction) and save it through WPLSoft. read_il decodes the program back
from the file. Everything runs offline; nothing is sent to a PLC.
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

from . import __version__
from .dvp import device_comments, insert_segments, patch, project_model, read_il, segment_comments, segments_match
from .il import expected_il, il_text, device_notes, validate

PROTOCOL_VERSION = "2025-06-18"
GUI_SCRIPT = Path(__file__).with_name("wplsoft_gui.py")
TEMPLATES = Path(__file__).with_name("templates")

RUNG_SCHEMA = {
    "type": "object",
    "properties": {"comment": {"type": "string"}, "elements": {"type": "array", "items": {"type": "object"}}},
    "required": ["elements"],
}
LADDER_PROPS = {
    "model": {"type": "string", "enum": ["SS2", "ES2"],
              "description": "Validation defaults to SS2. Writes infer the file model and reject mismatches."},
    "rungs": {"type": "array", "items": RUNG_SCHEMA},
    "aliases": {"type": "object", "additionalProperties": {"type": "string"},
                "description": "Device comment per address, e.g. {\"X0\": \"Start PB\"}"},
}

INSTRUCTIONS = (
    "Delta DVP-ES2/SS2 addresses: inputs X0.. and outputs Y0.. (octal: X7 then X10), relays M0..M4095, "
    "steps S0..S1023, timers T0..T255 (T0..T199 count in 100 ms: K30 = 3 s), 16-bit counters C0..C199. "
    "Contacts NO/NC/LDP/LDF [bit], comparisons EQ/NE/GT/GE/LT/LE [Dn, Dn|K], parallel "
    "{branch: [[...], [...]]}, then one output OUT/SET/RST, TMR/CNT [device, Kpreset], MOV [src, Ddest] "
    "or ADD/SUB/MUL/DIV [src1, src2, Ddest]. Sources: K-32768..K32767 or D0..999, D2000..4999 "
    "(ES2: ..9999). MUL/DIV write two registers. Guard DIV register divisors with series NE [divisor,K0]. "
    "Write each device from one rung only: a second OUT, TMR or CNT, or OUT mixed with SET/RST, is rejected. "
    "Use {kind, args, note?}. Rung comment is a segment; aliases and notes are device comments. "
    "Call delta_validate with model, then delta_new_project with matching template, delta_write_ladder, "
    "delta_compile and delta_read_il. Use a dedicated idle desktop. No PLC connection."
)


def _tools() -> list[dict[str, Any]]:
    def schema(props, required=()):
        return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}
    return [
        {"name": "list_templates", "description": "Empty project templates (PLC models) new_project can copy.",
         "inputSchema": schema({})},
        {"name": "new_project", "description": "Create an empty .dvp from a template (saved from WPLSoft 2.52). Refuses to overwrite.",
         "inputSchema": schema({"path": {"type": "string"}, "template": {"type": "string", "enum": ["SS2", "ES2"]}}, ["path"])},
        {"name": "validate", "description": "Check rungs (structure, ES2/SS2 device ranges, presets, duplicate coils) and return the IL they compile to. Writes nothing.",
         "inputSchema": schema(LADDER_PROPS, ["rungs"])},
        {"name": "write_ladder", "description": "Stage and verify a native WPLSoft save including segment and device comments. A populated project requires overwrite=true and is rebuilt from its model template. Keeps a backup.",
         "inputSchema": schema({**LADDER_PROPS, "path": {"type": "string"}, "overwrite": {"type": "boolean"}}, ["path", "rungs"])},
        {"name": "compile", "description": "Open a .dvp in WPLSoft and run Compiler > Instruction => Ladder and Ladder => Instruction. Returns error count and messages. Does not save.",
         "inputSchema": schema({"path": {"type": "string"}}, ["path"])},
        {"name": "read_il", "description": "Decode the program of a .dvp into instruction list, with device and segment comments. Needs no WPLSoft.",
         "inputSchema": schema({"path": {"type": "string"}}, ["path"])},
    ]


class Server:
    def __init__(self, gui_python: str | None, exe: str | None, allow_write: bool):
        self.gui_python = gui_python
        self.exe = exe
        self.allow_write = allow_write
        self._gui_lock = threading.Lock()

    def _gui(self, job: dict[str, Any]) -> dict[str, Any]:
        if not self.gui_python:
            raise RuntimeError("this tool needs --gui-python (Windows Python with pywinauto and pywin32)")
        if self.exe:
            job["exe"] = self.exe
        fd, job_path = tempfile.mkstemp(suffix=".json", prefix="delta_job_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(job, f)
        try:
            with self._gui_lock:
                done = subprocess.run([self.gui_python, str(GUI_SCRIPT), _win_path(job_path)],
                                      capture_output=True, text=True, timeout=300)
        finally:
            os.unlink(job_path)
        lines = [line for line in done.stdout.splitlines() if line.startswith("{")]
        if not lines:
            return {"ok": False, "error": "GUI driver printed no result", "stderr": done.stderr[-800:]}
        return json.loads(lines[-1])

    def _writable(self, path: str) -> Path:
        if not self.allow_write:
            raise PermissionError("writing is disabled; start the server with --allow-write")
        p = Path(path)
        if p.suffix.lower() != ".dvp" or p.is_symlink():
            raise ValueError("expected a non-symlink .dvp path")
        return p.resolve()

    def _write(self, path: Path, original: bytes, base: bytes, model: str, rungs: list, aliases: dict) -> dict:
        want = expected_il(rungs)
        notes = device_notes(rungs, aliases)
        comments = any(r.get("comment") for r in rungs)
        with tempfile.TemporaryDirectory(dir=path.parent, prefix="wpl_") as work:
            # WPLSoft can reuse segment rows by file stem, even across different directories.
            prefix = Path(work) / Path(work).name
            stage = prefix.with_suffix(".dvp")
            saved = prefix.with_name(prefix.name + "_il.dvp")
            stage.write_bytes(patch(base, want, notes))
            result = self._gui({"path": _win_path(str(stage)), "save_as": _win_path(str(saved))})
            result.update(written=False, model=model, rungs=len(rungs), rung_comments_written=False)
            for pass_number in range(2 if comments else 1):
                if not result.get("ok") or not result.get("saved"):
                    result["ok"] = False
                    return result
                data = saved.read_bytes()
                got = read_il(data)
                actual = device_comments(data)
                result.update(il=il_text(got), il_matches=got == want, model_matches=project_model(data) == model,
                              aliases_match=all(actual.get(k) == v for k, v in notes.items()))
                if not (result["il_matches"] and result["model_matches"] and result["aliases_match"]):
                    result.update(ok=False, expected_il=il_text(want), error="native readback mismatch")
                    return result
                if comments and pass_number == 0:
                    stage = prefix.with_name(prefix.name + "_ld.dvp")
                    stage.write_bytes(insert_segments(data, rungs))
                    saved = prefix.with_name(prefix.name + "_final.dvp")
                    check = self._gui({"path": _win_path(str(stage)), "save_as": _win_path(str(saved)),
                                       "from_ladder": True})
                    result["segment_compile"] = check
                    if not check.get("ok") or not check.get("saved"):
                        result.update(ok=False, saved=False, error_count=check.get("error_count"),
                                      error=check.get("error", "segment compile failed"))
                        return result
            if comments:
                if not segments_match(data, rungs):
                    result.update(ok=False, error="segment text or native rung placement mismatch")
                    return result
                result["rung_comments_written"] = True
            if path.is_symlink() or path.read_bytes() != original:
                raise RuntimeError("project changed during native compile; refusing to replace it")
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", suffix=".bak",
                                             delete=False) as backup:
                backup.write(original)
            os.replace(saved, path)
            result.update(written=True, backup=backup.name)
            return result

    def call(self, name: str, args: dict[str, Any]) -> Any:
        if name == "list_templates":
            return {"templates": ["ES2", "SS2"], "note": "Select the actual model. Default: SS2."}
        if name == "new_project":
            dest = self._writable(args["path"])
            model = args.get("template", "SS2")
            if model not in ("SS2", "ES2"):
                raise ValueError("expected template SS2 or ES2")
            template = TEMPLATES / f"{model}.dvp"
            dest.parent.mkdir(parents=True, exist_ok=True)
            with template.open("rb") as source, dest.open("xb") as target:
                shutil.copyfileobj(source, target)
            return {"ok": True, "path": str(dest.resolve()), "template": template.stem}
        if name == "read_il":
            data = Path(args["path"]).read_bytes()
            notes = {a: t for a, t in device_comments(data).items() if not _builtin_comment(a)}
            return {"model": project_model(data), "il": il_text(read_il(data)), "device_comments": notes,
                    "segment_comments": [{"row": r, "text": t} for r, t in segment_comments(data)]}
        rungs, aliases = args.get("rungs", []), args.get("aliases", {})
        if name == "validate":
            findings = validate(rungs, aliases, args.get("model", "SS2"))
            ok = not findings
            return {"ok": ok, "findings": [f.to_json() for f in findings],
                    "expected_il": il_text(expected_il(rungs)) if ok else None}
        if name == "write_ladder":
            path = self._writable(args["path"])
            if not path.exists():
                raise FileNotFoundError(f"{path} does not exist; use new_project first")
            original = path.read_bytes()
            model = project_model(original)
            if args.get("model", model) != model:
                return {"ok": False, "written": False, "error": f"project model is {model}"}
            findings = validate(rungs, aliases, model)
            if findings:
                return {"ok": False, "written": False, "findings": [f.to_json() for f in findings]}
            base = original
            if read_il(original) or segment_comments(original):
                if args.get("overwrite") is not True:
                    raise FileExistsError("populated project; overwrite=true rebuilds from the model template")
                base = (TEMPLATES / f"{model}.dvp").read_bytes()
            return self._write(path, original, base, model, rungs, aliases)
        if name == "compile":
            return self._gui({"path": _win_path(str(Path(args["path"]).resolve()))})
        raise KeyError(f"unknown tool {name!r}")


def _builtin_comment(addr: str) -> bool:
    """WPLSoft ships preset comments for special relays M1000.. and registers D1000.."""
    kind, number = addr[:1], addr[1:]
    return kind not in "XYMSTCD" or (kind in "MD" and number.isdigit() and 1000 <= int(number) < 2000)


def _win_path(path: str) -> str:
    """WSL /mnt/<d>/... -> D:\\...; Windows paths pass through."""
    if path.startswith("/mnt/") and len(path) > 6 and path[6] == "/":
        return f"{path[5].upper()}:\\" + path[7:].replace("/", "\\")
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
            sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
            sys.stdout.flush()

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
                "serverInfo": {"name": "delta-mcp", "version": __version__},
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
    parser = argparse.ArgumentParser(prog="delta-mcp", description=__doc__.splitlines()[0])
    parser.add_argument("--allow-write", action="store_true", help="enable new_project and write_ladder")
    parser.add_argument("--gui-python", default=os.environ.get("DELTA_GUI_PYTHON"),
                        help="Windows python.exe with pywinauto and pywin32")
    parser.add_argument("--wplsoft-exe", default=os.environ.get("WPLSOFT_EXE"))
    args = parser.parse_args(argv)
    serve(Server(args.gui_python, args.wplsoft_exe, args.allow_write))
    return 0


if __name__ == "__main__":
    sys.exit(main())
