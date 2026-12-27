"""Duplicate-coil check that runs before the Omron backend saves a project.

The CX-Programmer backend is a separate project that accepts duplicate coils, so
the router reads the unsaved rungs back and checks them itself. Block and
indirect writes (MOV, SETA, OUTB, ``OUT ,IR0``) are not compared.
"""
from __future__ import annotations

import json
import re
from typing import Any

from .backend import Backend, BackendError

COMMIT_TOOL = "commit_project"
# Tools that change what commit_project would save.
EDIT_TOOLS = frozenset({"replace_rung", "insert_rung", "delete_rung", "set_symbol",
                        "add_section", "rename_section", COMMIT_TOOL})
NOTES = {COMMIT_TOOL: " multi-plc-agent checks every rung first and refuses to save duplicate coils."}

_LATCHES = {"SET", "RSET", "KEEP"}
_BIT_OUTPUTS = _LATCHES | {"OUT", "OUTNOT", "DIFU", "DIFD"}
_TIMERS = {"TIM", "TIMX", "TIMH", "TIMHX", "TMHH", "TMHHX", "TIMU", "TIMUX", "TMUH", "TMUHX",
           "TTIM", "TTIMX", "TIMW", "TIMWX", "TMHW", "TMHWX"}
_COUNTERS = {"CNT", "CNTX", "CNTR", "CNTRX", "CNTW", "CNTWX"}
_BIT = re.compile(r"(CIO|[A-Z]|E[0-9A-F]+_)?0*(\d+)\.0?(\d+)")


def _canonical(kind: str, operand: str) -> str | None:
    """Address written by an instruction; None when the operand is not one fixed bit."""
    if kind not in _BIT_OUTPUTS:
        area = "T" if kind in _TIMERS else "C"
        number = operand.removeprefix(area)
        if number.isdecimal():
            return f"{area}{int(number):04d}"
    elif match := _BIT.fullmatch(operand):
        area, word, bit = match.groups()
        return f"{'' if area in (None, 'CIO') else area}{word}.{int(bit):02d}"
    if "," in operand or re.fullmatch(r"TR\d+", operand):
        return None  # index-register operand, or a temporary relay that is reused by design
    return operand


def duplicate_coils(rungs: list[dict[str, Any]], symbols: dict[str, dict[str, str]]) -> list[str]:
    """Describe every coil written twice. ``symbols`` maps program -> upper-case name -> address."""
    writers: dict[tuple[str, str], tuple[str, str]] = {}
    errors = []
    for rung in rungs:
        program = rung["program"]
        known = symbols.get(program, {})
        where = f"{program}/{rung['section']} rung {rung['index']}"
        for line in rung["instructions"]:
            parts = line.upper().split()
            if parts[:2] == ["OUT", "NOT"]:
                parts[:2] = ["OUTNOT"]
            if len(parts) < 2:
                continue
            kind = re.sub(r"\(\d+\)$", "", parts[0].lstrip("!@%"))
            if kind not in _BIT_OUTPUTS | _TIMERS | _COUNTERS:
                continue
            name = parts[1]
            address = _canonical(kind, known.get(name) or name)
            if address is None:
                continue
            # A name missing from the symbol tables may be local to its program.
            unresolved = name not in known and not re.fullmatch(r"[TC]\d{4}|.+\.\d\d", address)
            key = (program if unresolved else "", address)
            if key not in writers:
                writers[key] = (kind, where)
                continue
            first, at = writers[key]
            if {first, kind} <= _LATCHES and not first == kind == "KEEP":
                if kind == "KEEP":
                    writers[key] = (kind, where)  # so that a second KEEP is still found
                continue
            shown = address if address == name else f"{address} ({name})"
            errors.append(f"{where}: duplicate coil: {shown} is already written by {first} in {at} "
                          "(counted from 0); a later rung overrides an earlier one, so write it once")
    return errors


def check_project(backend: Backend) -> list[str]:
    """Read the unsaved project and return its duplicate coils.

    Raises BackendError when the project cannot be read completely.
    """
    def read(tool: str, **arguments: Any) -> Any:
        result = backend.request("tools/call", {"name": tool, "arguments": arguments})
        text = result["content"][0]["text"]
        if result.get("isError"):
            raise BackendError(f"{tool}: {text}")
        return json.loads(text)

    try:
        summary = read("project_summary")
        # The other read tools only cover the first program. Search joins each rung's
        # instructions and comment with spaces, so a space matches every rung.
        rungs = read("search_project", query=" ", result_type="rung")
        main = summary["program"]
        expected = sum(section["rung_count"] for section in summary["sections"])
        found = sum(rung["program"] == main for rung in rungs)
        if found != expected:
            raise BackendError(f"read {found} of {expected} rungs in {main}")
        shared = {row["name"].upper(): row["address"].upper() for row in read("list_symbols", scope="global")}
        local = {row["name"].upper(): row["address"].upper() for row in read("list_symbols", scope="local")}
        symbols = {rung["program"]: shared for rung in rungs}
        symbols[main] = shared | local
        return duplicate_coils(rungs, symbols)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as error:
        raise BackendError(f"unexpected reply: {type(error).__name__}: {error}") from error


def refusal(backend: Backend, tool: str, arguments: dict[str, Any]) -> dict[str, Any] | None:
    if tool != COMMIT_TOOL:
        return None
    try:
        errors = check_project(backend)
    except BackendError as error:
        return {"error": f"not saved: the duplicate-coil check could not read the project: {error}", "saved": False}
    if errors:
        return {"error": f"not saved: {len(errors)} duplicate coil(s)", "errors": errors, "saved": False}
    return None


def annotate(backend: Backend, tool: str, arguments: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    return result
