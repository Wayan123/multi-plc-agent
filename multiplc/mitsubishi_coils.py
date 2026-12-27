"""Duplicate-coil check for ladder versions saved by the GX Works2 backend.

GXWorks Agent saves a version even when a coil is written twice, and its import
tool does not look for that. The router reads the saved instructions, reports
duplicates with the save and with the file paths, and refuses to import such a
version into GX Works2.
Only the selected program is checked. Block, range and index-modified writes
(ZRST, MOV K4Y0, ``OUT Y0Z0``) are not compared.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from .backend import Backend, BackendError

IMPORT_TOOL = "import_current_program_to_gxworks2"
ARTIFACTS_TOOL = "get_project_artifacts"
# Tools whose reply names a saved version.
REPORT_TOOLS = frozenset({"create_program_candidate", "patch_program", "edit_gxw_project", ARTIFACTS_TOOL})
# Reports, and tools that change which version is selected.
EDIT_TOOLS = REPORT_TOOLS | {IMPORT_TOOL, "create_project", "select_project", "import_gxw_project",
                           "create_st_candidate", "create_fbd_candidate", "create_sfc_candidate"}
NOTES = {IMPORT_TOOL: " multi-plc-agent checks the ladder first and refuses to import duplicate coils."}
NOTES |= dict.fromkeys(REPORT_TOOLS, " multi-plc-agent lists duplicate coils of the saved ladder in data.duplicate_coils.")

_HOLDING = {"SET", "RST", "ALT", "ALTP", "FF"}
_WRITERS = _HOLDING | {"OUT", "OUTH", "PLS", "PLF"}
_DEVICE = re.compile(r"(SB|SM|ST|LC|DY|[A-Z])0*([0-9A-F]+)")
_INDEXED = re.compile(r"[A-Z]{1,2}[0-9A-F]+[VZ]\d+")


def duplicate_coils(networks: list[dict[str, Any]]) -> list[str]:
    """Describe every coil written twice in one ladder program."""
    writers: dict[str, list[tuple[str, str, str]]] = {}
    errors = []
    state = ""  # active STL step; only one step of a sequence normally runs, so steps may reuse a coil
    for network in networks:
        where = network["id"]
        for row in network["instructions"]:
            kind, args = row["op"].upper(), row["args"]
            if kind == "STL":
                state = args[0].upper()
            elif kind == "RET":
                state = ""
            if kind not in _WRITERS or not args:
                continue
            address = args[0].upper()
            if _INDEXED.fullmatch(address):
                continue
            if match := _DEVICE.fullmatch(address):
                address = "".join(match.groups())
                if kind == "RST" and match[1] in ("T", "ST", "C", "LC"):
                    continue  # resetting a timer or counter is not a second coil
            earlier = writers.setdefault(address, [])
            for first, at, step in earlier:
                if {first, kind} <= _HOLDING or (step and state and step != state):
                    continue
                errors.append(f"{where}: duplicate coil: {address} is already written by {first} in {at}; "
                              "a later network overrides an earlier one, so write it once")
                break
            earlier.append((kind, where, state))
    return errors


def check_project(backend: Backend) -> tuple[str, list[str]] | None:
    """Return the selected version and its duplicate coils, or None when it has no ladder.

    Raises BackendError when the version cannot be read.
    """
    result = backend.request("tools/call", {"name": ARTIFACTS_TOOL, "arguments": {}})
    try:
        text = result["content"][0]["text"]
        if result.get("isError"):
            raise BackendError(f"{ARTIFACTS_TOOL}: {text}")
        data = json.loads(text)["data"]
        path = next((row["path"] for row in data["artifacts"] if row["id"] == "ir" and row["available"]), None)
        if path is None:
            return None
        if os.name == "posix" and (drive := re.match(r"([A-Za-z]):\\", path)):  # Windows backend, router in WSL
            path = f"/mnt/{drive[1].lower()}/" + path[3:].replace("\\", "/")
        program = json.loads(Path(path).read_text(encoding="utf-8"))
        return data["version_id"], duplicate_coils(program["networks"])
    except (AttributeError, IndexError, KeyError, OSError, TypeError, ValueError) as error:
        raise BackendError(f"unexpected reply: {type(error).__name__}: {error}") from error


def refusal(backend: Backend, tool: str) -> dict[str, Any] | None:
    if tool != IMPORT_TOOL:
        return None
    try:
        checked = check_project(backend)
        if checked is None:
            raise BackendError("the selected version has no readable ladder")
    except BackendError as error:
        return {"error": f"not imported: the duplicate-coil check could not run: {error}", "imported": False}
    if checked[1]:
        return {"error": f"not imported: {len(checked[1])} duplicate coil(s)", "errors": checked[1], "imported": False}
    return None


def annotate(backend: Backend, tool: str, result: dict[str, Any]) -> dict[str, Any]:
    """Add the duplicate coils of the version named in a reply."""
    if tool not in REPORT_TOOLS or result.get("isError"):
        return result
    try:
        payload = json.loads(result["content"][0]["text"])
        saved = payload["data"].get("version_id")
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return result
    if not saved:
        return result  # still waiting for approval
    try:
        checked = check_project(backend)
        if checked is None:
            return result
        if checked[0] != saved:
            raise BackendError(f"version {checked[0]} is selected instead of {saved}")
        if not checked[1]:
            return result
        extra: dict[str, Any] = {"duplicate_coils": checked[1], "duplicate_coils_note":
                                 f"{saved} is only a draft: correct these before using its CSV or GXW; multi-plc-agent refuses to import it"}
    except BackendError as error:
        extra = {"duplicate_coils_note": f"{saved} is saved, but the duplicate-coil check could not run: {error}"}
    payload["data"].update(extra)
    result["content"][0]["text"] = json.dumps(payload, ensure_ascii=False)
    if "structuredContent" in result:
        result["structuredContent"] = payload
    return result
