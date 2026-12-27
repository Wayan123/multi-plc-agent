"""Rung model for Haiwell Happy: validation, keystroke plan and expected IL.

The keyboard writer uses documented shortcuts (HaiwellHappy_en.chm, "Programming"):
Ctrl+L add network, F9 series contact, F10 parallel contact, F11 output coil,
Ctrl+2 normally closed, Enter edits the operand, "ADDR//text" sets a component
comment, typing the first letter of an instruction opens its input box.
The result is checked by exporting IL (Tools > Convert program to IL) and
comparing it with `expected_il`.

Rung JSON:
    {"comment": "Run request",
     "elements": [
        {"branch": [[{"kind": "NO", "args": ["X0"], "note": "Start"}],
                    [{"kind": "NO", "args": ["M0"]}]]},
        {"kind": "NC", "args": ["X1"], "note": "Stop"},
        {"kind": "OUT", "args": ["M0"], "note": "Run request"}]}

Limits of the keystroke path (validated): one output per rung, at the end;
a branch's first leg is a single contact on the main line, other legs are one
or more contacts; branches are not nested.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

CONTACTS = ("NO", "NC")
# kind -> argument names; IL rendering in _output_il
OUTPUTS = {
    "OUT": ("coil",),
    "SET": ("bit",),
    "RST": ("target",),
    "TON": ("timer", "ticks"),
    "CTU": ("counter", "preset"),
}
BIT = re.compile(r"(X|Y|M|S|T|C|SM)(0|[1-9][0-9]{0,4})")
LAST = {"X": 1023, "Y": 1023, "M": 12287, "T": 1023, "C": 255, "S": 2047, "SM": 215}
TIME_BASES = {"1s": 0x08, "100ms": 0x48, "10ms": 0x88}
SENDKEYS_SPECIAL = set("+^%~(){}[]")


@dataclass
class Finding:
    level: str
    rung: int | None
    message: str

    def to_json(self) -> dict[str, Any]:
        return {"level": self.level, "rung": self.rung, "message": self.message}


def _is_contact(e: Any) -> bool:
    return isinstance(e, dict) and e.get("kind") in CONTACTS


def validate(rungs: list[dict[str, Any]], aliases: dict[str, str] | None = None,
             method: str = "keys") -> list[Finding]:
    out: list[Finding] = []
    block = method == "hwb"

    def err(i: int | None, msg: str) -> None:
        out.append(Finding("error", i, msg))

    def text_ok(value: Any, component: bool = False) -> bool:
        if not isinstance(value, str) or not value.isprintable() or "//" in value:
            return False
        if not block:
            return True
        if component:
            return value.isascii() and not any(ch in value for ch in ',"') and len(value) <= 40
        return len(value.encode("utf-16le")) <= 240

    def bit(addr: Any) -> bool:
        match = isinstance(addr, str) and BIT.fullmatch(addr)
        return bool(match and int(match[2]) <= LAST[match[1]])

    def note(i, elem):
        if not text_ok(elem.get("note", ""), True):
            err(i, "invalid component note: one line without '//'; hwb needs ASCII, no comma or quote, max 40")

    def inputs(i, items, depth=0):
        for e in items:
            if isinstance(e, dict) and "branch" in e:
                legs = e["branch"]
                if depth >= (2 if block else 1):
                    err(i, "branch nesting exceeds writer limit")
                elif set(e) != {"branch"} or not isinstance(legs, list) or len(legs) < 2:
                    err(i, "a branch needs at least two legs and no extra fields")
                else:
                    for k, leg in enumerate(legs):
                        if not isinstance(leg, list) or not leg:
                            err(i, "empty leg")
                        elif not block and k == 0 and len(leg) != 1:
                            err(i, "the first leg of a branch must be exactly one contact")
                        else:
                            inputs(i, leg, depth + 1)
                continue
            if not _is_contact(e) or set(e) - {"kind", "args", "note"}:
                err(i, "expected a NO or NC contact")
                continue
            args = e.get("args")
            if not isinstance(args, list) or len(args) != 1 or not bit(args[0]):
                err(i, "contact needs one valid bit address")
            note(i, e)

    if method not in ("keys", "hwb"):
        return [Finding("error", None, "method must be keys or hwb")]
    if not isinstance(rungs, list) or not rungs:
        return [Finding("error", None, "no rungs")]
    if block and len(rungs) > 128:
        return [Finding("error", None, "hwb supports at most 128 rungs")]
    writers: dict[str, tuple[str, int]] = {}  # address -> first OUT/SET/RST/TON/CTU and its rung
    for i, rung in enumerate(rungs):
        if not isinstance(rung, dict) or not isinstance(rung.get("elements"), list):
            err(i, "rung must be {comment?, elements: [...]}")
            continue
        if not text_ok(rung.get("comment", "")):
            err(i, "invalid rung comment: one line without '//' (hwb: max 120 UTF-16 units)")
        if len(rung["elements"]) < 2:
            err(i, "a rung needs at least one contact and one output")
            continue
        *series, output = rung["elements"]
        before = len(out)
        inputs(i, series)
        kind = output.get("kind") if isinstance(output, dict) else None
        if not isinstance(kind, str) or kind not in OUTPUTS or set(output) - {"kind", "args", "note", "time_base"}:
            err(i, f"last element must be one of {sorted(OUTPUTS)}")
            continue
        args = output.get("args")
        if not isinstance(args, list) or len(args) != len(OUTPUTS[kind]) or not bit(args[0]):
            err(i, f"{kind} needs {list(OUTPUTS[kind])} with a valid target address")
            continue
        addr = args[0]
        if kind == "TON" and (not addr.startswith("T") or 252 <= int(addr[1:]) <= 255):
            err(i, "TON needs a timer like T0; T252..T255 have a fixed 1ms base")
        if kind == "CTU" and not addr.startswith("C"):
            err(i, "CTU needs a counter like C0")
        if kind in ("OUT", "SET", "RST") and (addr.startswith("X") or
                (block and (addr.startswith("SM") or (kind != "RST" and addr[0] in "TC")))):
            err(i, f"{kind} target must be a writable bit")
        if "time_base" in output and (kind != "TON" or not isinstance(output["time_base"], str)
                                      or output["time_base"] not in (TIME_BASES if block else ("1s",))):
            err(i, "time_base is only valid on TON; use hwb for 10ms or 100ms")
        if kind in ("TON", "CTU") and not (re.fullmatch(r"[1-9][0-9]{0,4}", str(args[1]))
                                           and int(args[1]) <= 32767):
            err(i, f"{kind} preset must be an integer 1..32767")
        note(i, output)
        if block and len(out) == before and len(expected_il([rung])) > 16:
            err(i, "hwb supports at most 16 IL instructions per rung, including branch joins")
        if kind == "RST" and addr[0] in "TC":
            continue  # resetting a timer or counter is not a second coil
        first, at = writers.setdefault(addr, (kind, i))
        if at != i and not {first, kind} <= {"SET", "RST"}:
            err(i, f"duplicate coil: {addr} is already written by {first} in rung {at} (counted from 0); "
                   "a later rung overrides an earlier one, so write it once")
    if aliases is not None and not isinstance(aliases, dict):
        err(None, "aliases must be an address-to-comment object")
    else:
        for addr, text in (aliases or {}).items():
            if not bit(addr) or not text_ok(text, True):
                err(None, f"invalid alias {addr!r}: check address and component note limits")
    return out


def _escape(text: str) -> str:
    return "".join("{%s}" % ch if ch in SENDKEYS_SPECIAL else ch for ch in text)


class _Comments:
    """Attach each address comment once, at the first operand that uses it."""

    def __init__(self, aliases: dict[str, str]):
        self.pending = dict(aliases)

    def operand(self, addr: str, note: str | None) -> str:
        text = note or self.pending.get(addr)
        self.pending.pop(addr, None)
        return _escape(f"{addr}//{text}" if text else addr)


def _contact_keys(c: dict[str, Any], insert_key: str, comments: _Comments) -> list[str]:
    keys = [insert_key]
    if c["kind"] == "NC":
        keys.append("^2")
    keys += ["{ENTER}", comments.operand(str(c["args"][0]), c.get("note")) + "{ENTER}"]
    return keys


def _output_keys(o: dict[str, Any], comments: _Comments) -> list[str]:
    kind, args = o["kind"], [str(a) for a in o["args"]]
    if kind == "OUT":
        return ["{F11}", "{ENTER}", comments.operand(args[0], o.get("note")) + "{ENTER}"]
    # instruction input box: first letter opens it, the rest + Enter inserts
    keys = ["{RIGHT}", kind[0], kind[1:] + "{ENTER}", "{ENTER}"]
    if kind in ("SET", "RST"):
        return keys + [comments.operand(args[0], o.get("note")) + "{ENTER}"]
    target, preset = args
    return keys + [preset + "{ENTER}", comments.operand(target, o.get("note")) + "{ENTER}"]


def plan(rungs: list[dict[str, Any]], aliases: dict[str, str] | None = None) -> dict[str, Any]:
    """Keystroke steps for the GUI driver: {"k": keys} or {"comment": text}."""
    comments = _Comments(aliases or {})
    steps: list[dict[str, Any]] = [{"k": "^a"}, {"k": "{DEL}"}]
    for i, rung in enumerate(rungs):
        steps.append({"k": "^l", "rung": i})
        if rung.get("comment"):
            steps.append({"comment": rung["comment"]})
        *inputs, output = rung["elements"]
        tops = [e["branch"][0][0] if "branch" in e else e for e in inputs]
        for c in tops:
            steps += [{"k": k} for k in _contact_keys(c, "{F9}", comments)]
        # Main-line contacts sit in adjacent grid cells, so LEFT/RIGHT step one
        # contact at a time; the cells before the output are empty wire whose
        # count depends on the rung width. Add branches while the cursor is
        # still on the contacts, walk back to the last contact, then the output.
        last = len(tops) - 1
        cursor = last
        for j in range(last, -1, -1):
            if "branch" not in inputs[j]:
                continue
            steps += [{"k": "{LEFT}"}] * (cursor - j)
            cursor = j
            # F10 inserts directly under the main contact, so add legs bottom-up
            for leg in reversed(inputs[j]["branch"][1:]):
                steps += [{"k": k} for k in _contact_keys(leg[0], "{F10}", comments)]
                for c in leg[1:]:
                    steps += [{"k": k} for k in _contact_keys(c, "{F9}", comments)]
                steps += [{"k": "{LEFT}"}] * (len(leg) - 1) + [{"k": "{UP}"}]
        # a leg of n contacts widens its branch to n grid cells, and the main
        # line gets empty cells over the extra ones, each one more RIGHT press
        steps += [{"k": "{RIGHT}"}] * sum(
            max(len(leg) for leg in inputs[p]["branch"]) if "branch" in inputs[p] else 1
            for p in range(cursor, last))
        steps += [{"k": k} for k in _output_keys(output, comments)]
    return {"steps": steps, "unapplied_aliases": comments.pending}


def _contact_il(c: dict[str, Any], op: str) -> tuple[str, list[str]]:
    return (op + ("I" if c["kind"] == "NC" else ""), [str(c["args"][0])])


def _output_il(o: dict[str, Any]) -> tuple[str, list[str]]:
    kind, args = o["kind"], [str(a) for a in o["args"]]
    if kind == "TON":
        return ("TON." + o.get("time_base", "1s"), [args[1], args[0], "TV" + args[0][1:]])
    if kind == "CTU":
        return ("CTU", [args[1], args[0], "CV" + args[0][1:]])
    return (kind, args)


def expected_il(rungs: list[dict[str, Any]]) -> list[tuple[str, list[str]]]:
    il: list[tuple[str, list[str]]] = []

    def series(items):
        for pos, e in enumerate(items):
            if "branch" not in e:
                il.append(_contact_il(e, "LD" if pos == 0 else "AND"))
                continue
            first, *others = e["branch"]
            series(first)
            for leg in others:
                if len(leg) == 1 and _is_contact(leg[0]):
                    il.append(_contact_il(leg[0], "OR"))
                else:
                    series(leg)
                    il.append(("ORB", []))
            if pos:
                il.append(("ANDB", []))

    for rung in rungs:
        *inputs, output = rung["elements"]
        series(inputs)
        il.append(_output_il(output))
    return il


def parse_il(text: str, block: str = "MainLD") -> list[tuple[str, list[str]]]:
    """Instructions of one program block from a Convert-program-to-IL export."""
    out: list[tuple[str, list[str]]] = []
    inside = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("Main program:") or line.startswith("Sub program:") or line.startswith("Int program:"):
            inside = f"[PGB:{block}]" in line
            continue
        if not inside or not line or line == "END":
            continue
        mnemonic, _, rest = line.partition(" ")
        ops = [p.strip() for p in rest.split(",")] if rest.strip() else []
        out.append((mnemonic, ops))
    return out


def il_text(il: list[tuple[str, list[str]]]) -> list[str]:
    return [f"{m:<11} {', '.join(ops)}".rstrip() for m, ops in il]
