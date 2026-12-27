"""Duplicate-coil check for TIA Portal ladder.

TIA Portal compiles duplicate coils without an error or a warning. The router
reads S7DCL ladder files before they are imported and refuses duplicates. After
a PLC compile it exports the blocks and reports duplicates across the whole
program, which also covers blocks that came in as XML or were already there.
SCL assignments, block and indexed writes, know-how-protected blocks, and two
tags that share an address are not compared.
"""
from __future__ import annotations

import json
import ntpath
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Iterator

from .backend import Backend, BackendError, backend_path, local_path

IMPORT_TOOLS = {name.casefold(): name for name in (
    "ImportFromDocuments", "ImportBlocksFromDocuments", "ScaffoldProject")}
COMPILE_TOOLS = {name.casefold(): name for name in ("CompileAndDiagnosePlc", "CompileSoftware")}
PROXY_TOOL = "CallTool"
EDIT_TOOLS = frozenset({*IMPORT_TOOLS.values(), *COMPILE_TOOLS.values(), PROXY_TOOL})
NOTES = dict.fromkeys(IMPORT_TOOLS.values(),
                      " multi-plc-agent reads the .s7dcl files first and refuses ladder with duplicate coils.")
NOTES |= dict.fromkeys(COMPILE_TOOLS.values(),
                       " TIA Portal does not report duplicate coils; multi-plc-agent lists them in duplicate_coils.")

_LATCHES = {"S_COIL", "R_COIL"}
_BOXES = {"S_SR", "S_RS"}
_COMMENT = re.compile(r"""("[^"\n]*"|'[^'\n]*')|//[^\n]*|\(\*.*?\*\)|/\*.*?\*/""", re.S)
_OPERAND = r'#?(?:"[^"\n]+"|[\w%]+)(?:\[(?:[^\[\]]|\[[^\[\]]*\])*\]|\s*\.\s*(?:"[^"\n]+"|[\w%]+))*'
# TIA Portal V20 exports a template before the bracket: TON{ time_type := Time }(
_OPEN = r"\s*(?:[{][^{}]*[}]\s*)?\("
_TOKEN = re.compile(rf"""
    (?P<instance>{_OPERAND.replace('#', '[#]')})\s*\.\s*(?P<box>TONR|TON|TOF|TP|CTUD|CTU|CTD){_OPEN}
    | "[^"\n]*" | '[^'\n]*'
    | (?<![.\#])\b(?P<coil>(?:[ISRPN]_)?COIL|S_SR|S_RS){_OPEN}
    | (?P<word>\w+)""", re.I | re.X)
_TARGET = re.compile(rf"\s*(?:Top\s*(?:=>|:=)\s*)?({_OPERAND})\s*[,)]", re.I)
_TEMP = re.compile(r"\bVAR_TEMP\b(.*?)\bEND_VAR\b", re.S | re.I)
_DECLARED = re.compile(r'("[^"\n]+"|\w+)\s*(?:\{[^}]*\}\s*)?:(?!=)')
_VARIABLE_INDEX = re.compile(r"\[[^\]]*[^\d\s,\]-]")


def _name(operand: str) -> str:
    return re.sub(r'"|\s*(?=\.)|(?<=\.)\s*', "", operand).upper()


def _writers(source: str) -> Iterator[tuple[int, str, str]]:
    """Yield (network, instruction, operand) for every coil, timer and counter in the ladder."""
    source = _COMMENT.sub(lambda match: match[1] or " ", source)
    temps = {_name(name) for body in _TEMP.findall(source) for name in _DECLARED.findall(body)}
    network, in_rung = 0, False
    for token in _TOKEN.finditer(source):
        word = (token["word"] or "").upper()
        if word == "NETWORK":
            network += 1
        elif word in ("RUNG", "END_RUNG"):
            in_rung = word == "RUNG"
        if not in_rung or not (token["coil"] or token["box"]):
            continue
        kind, operand = (token["coil"] or token["box"]).upper(), token["instance"]
        if token["coil"]:
            target = _TARGET.match(source, token.end())
            if not target:
                raise BackendError(f"cannot read the operand of {token['coil']} in network {network}")
            operand = target[1]
        if _VARIABLE_INDEX.search(operand):
            continue
        name = _name(operand)
        if name.startswith("#") and re.split(r"[.\[]", name[1:])[0] in temps:
            continue  # a temporary is scratch memory inside one block call
        yield network, kind, name


def duplicate_coils(blocks: list[tuple[str, str]]) -> list[str]:
    """Describe every coil written twice. ``blocks`` holds (block name, S7DCL source)."""
    writers: dict[tuple[str, str], list[tuple[str, str]]] = {}
    errors = []
    for block, source in blocks:
        try:
            for network, kind, name in _writers(source):
                where = f"{block} network {network}"
                earlier = writers.setdefault((block if name.startswith("#") else "", name), [])
                for first, at in earlier:
                    if {first, kind} <= _LATCHES | _BOXES and not {first, kind} <= _BOXES:
                        continue
                    errors.append(f"{where}: duplicate coil: {name} is already written by {first} in {at}; "
                                  "a later network overrides an earlier one, so write it once")
                    break
                earlier.append((kind, where))
        except BackendError as error:
            raise BackendError(f"{block}: {error}") from error
    return errors


def _call(tool: str, arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Tool and arguments that will run; CallTool ignores the case of both."""
    arguments = {key.casefold(): value for key, value in arguments.items()}
    if tool == PROXY_TOOL:
        tool = str(arguments.get("name", "")).strip()
        arguments = _object(arguments.get("argumentsjson"))
    return tool.casefold(), arguments


def _object(text: Any) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        return {}  # the backend rejects it with its own message
    return {key.casefold(): item for key, item in value.items()} if isinstance(value, dict) else {}


def _sources(tool: str, arguments: dict[str, Any]) -> list[tuple[str, str]]:
    """Read the ladder files that an import tool is about to use."""
    if tool == "scaffoldproject":
        documents = _object(arguments.get("spec")).get("laddocs")
        wanted = [(item.get("importPath"), item.get("name")) for item in documents or [] if isinstance(item, dict)]
    else:
        wanted = [(arguments.get("importpath"), arguments.get("filenamewithoutextension"))]
    blocks = []
    for folder, name in wanted:
        if not isinstance(folder, str) or not (ntpath.isabs(folder) or Path(folder).is_absolute()):
            raise BackendError(f"importPath must be an absolute folder, not {folder!r}")
        directory = Path(local_path(folder))
        try:
            if tool == "importblocksfromdocuments":
                pattern = re.compile(arguments.get("regexname") or "")
                files = sorted(path for path in directory.iterdir()
                               if path.suffix.lower() == ".s7dcl" and pattern.search(path.stem))
            else:
                files = [directory / f"{name}.s7dcl"]
            blocks += [(path.stem, path.read_text(encoding="utf-8-sig")) for path in files]
        except (OSError, TypeError, ValueError, re.error) as error:
            raise BackendError(str(error)) from error
    return blocks


def check_program(backend: Backend, software_path: str) -> list[str]:
    """Export the compiled blocks to a temporary folder and return their duplicate coils."""
    try:
        with tempfile.TemporaryDirectory(prefix="multiplc-tia-", ignore_cleanup_errors=True) as folder:
            result = backend.request("tools/call", {"name": "ExportBlocksAsDocuments", "arguments": {
                "softwarePath": software_path, "exportPath": backend_path(backend.spec, folder)}})
            if result.get("isError"):
                raise BackendError(f"ExportBlocksAsDocuments: {result['content'][0]['text']}")
            files = sorted(Path(folder).glob("*.s7dcl"))
            if not files:
                raise BackendError("TIA Portal exported no blocks")
            return duplicate_coils([(path.stem, path.read_text(encoding="utf-8-sig")) for path in files])
    except (IndexError, KeyError, OSError, subprocess.SubprocessError, TypeError, ValueError) as error:
        raise BackendError(f"{type(error).__name__}: {error}") from error


def refusal(backend: Backend, tool: str, arguments: dict[str, Any]) -> dict[str, Any] | None:
    tool, arguments = _call(tool, arguments)
    if tool not in IMPORT_TOOLS:
        return None
    try:
        errors = duplicate_coils(_sources(tool, arguments))
    except BackendError as error:
        return {"error": f"not imported: the duplicate-coil check could not read the ladder: {error}", "imported": False}
    if errors:
        return {"error": f"not imported: {len(errors)} duplicate coil(s)", "errors": errors, "imported": False}
    return None


def annotate(backend: Backend, tool: str, arguments: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Add the duplicate coils of the whole program to a compile reply."""
    tool, arguments = _call(tool, arguments)
    if tool not in COMPILE_TOOLS or result.get("isError"):
        return result
    try:
        payload = json.loads(result["content"][0]["text"])
    except (IndexError, KeyError, TypeError, ValueError):
        return result
    if not isinstance(payload, dict) or payload.get("errorCount"):
        return result  # TIA Portal does not export blocks that failed to compile
    try:
        errors = check_program(backend, arguments.get("softwarepath", ""))
        extra: dict[str, Any] = {"duplicate_coils": errors} if errors else {}
    except BackendError as error:
        extra = {"duplicate_coils_note": f"the duplicate-coil check could not run: {error}"}
    if extra:
        result["content"][0]["text"] = json.dumps(payload | extra, ensure_ascii=False)
        if isinstance(result.get("structuredContent"), dict):
            result["structuredContent"] |= extra
    return result
