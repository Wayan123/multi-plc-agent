"""Read and patch WPLSoft .dvp project files (observed with WPLSoft 2.52, DVP-SS2/ES2).

Layout seen in files saved by WPLSoft:
- 0x000..0x0FF  header; the byte at 0x5E is the key of the program area.
- 0x100..       program area: one 16-bit little-endian word per step, every
                byte XOR-ed with the key; unused steps read 0xFFFF. Its size is
                the PLC's step capacity (7920 steps on SS2).
- after it      plain-text sections "<TypeBegin>\\nFunction=<name>\\n<TypeEnd>\\n
                <DataBegin>\\n...<DataEnd>". Device comments are lines
                "X0$&Start PB" in "Function=Device Comment". Segment comments
                follow in "<SegCmt>\\n<row><Cnt=n>\\ntext...</SegCmt>" (row = ladder row),
                with a corresponding <SMT> row in the native ladder layout.
WPLSoft opens a file whose header was left unchanged after the program area
was rewritten (it does not check the header word at 0x56). The GUI driver
still saves the project once through WPLSoft after compiling so the header is
WPLSoft's own.
"""
from __future__ import annotations

import re
import struct

from .il import EMPTY, Instr, decode, encode, rung_il

KEY_OFFSET = 0x5E
PROGRAM_OFFSET = 0x100
DEVICE_COMMENT = b"Function=Device Comment\n<TypeEnd>\n<DataBegin>\n"
SEG = re.compile(rb"<SegCmt>\n(.*?)</SegCmt>", re.S)
SEG_ENTRY = re.compile(rb"<(\d+)><Cnt=(\d+)>\n")
ROW_BYTES = 60  # twelve five-byte ladder cells
STEP_ENTRY = struct.Struct("<II")  # ladder row, instruction step


class DvpError(ValueError):
    pass


def _check(data: bytes) -> None:
    if len(data) < PROGRAM_OFFSET + 2 or b"<PrjectEnd>" not in data or DEVICE_COMMENT not in data:
        raise DvpError("not a WPLSoft .dvp project (missing program area or text sections)")


def project_model(data: bytes) -> str:
    _check(data)
    header = data[0x4A:0x56]
    if header == bytes.fromhex("0400d8008813010100010800"):
        return "ES2"
    if header == bytes.fromhex("0500d8000000010100010f00"):
        return "SS2"
    raise DvpError("expected a WPLSoft 2.52 ES2 or SS2 project")


def program_area(data: bytes) -> tuple[int, int, list[int]]:
    """(key, capacity in steps, decrypted words of the whole program area)."""
    _check(data)
    key = data[KEY_OFFSET]
    words: list[int] = []
    end_seen = False
    for pos in range(PROGRAM_OFFSET, len(data) - 1, 2):
        w = (data[pos] ^ key) | ((data[pos + 1] ^ key) << 8)
        if w == EMPTY:
            end_seen = True
        elif end_seen:
            break
        words.append(w)
    if not end_seen:
        raise DvpError("program area end not found")
    return key, len(words), words


def program_words(data: bytes) -> list[int]:
    _, _, words = program_area(data)
    return words[: words.index(EMPTY)]


def read_il(data: bytes) -> list[Instr]:
    return decode(program_words(data))


def device_comments(data: bytes) -> dict[str, str]:
    _check(data)
    start = data.index(DEVICE_COMMENT) + len(DEVICE_COMMENT)
    body = data[start: data.index(b"<DataEnd>", start)]
    out = {}
    for line in body.decode("latin-1").split("\n"):
        addr, sep, text = line.partition("$&")
        if sep:
            out[addr] = text
    return out


def segment_comments(data: bytes) -> list[tuple[int, str]]:
    m = SEG.search(data)
    if not m:
        return []
    body, out, pos = m.group(1), [], 0
    while pos < len(body):
        e = SEG_ENTRY.match(body, pos)
        if not e:
            raise DvpError(f"unreadable segment comment at {body[pos:pos + 20]!r}")
        n = int(e.group(2))
        if e.end() + n > len(body):
            raise DvpError("truncated segment comment")
        out.append((int(e.group(1)), body[e.end(): e.end() + n].decode("latin-1")))
        pos = e.end() + n
    return out


def _layout(data: bytes) -> tuple[int, int, int, dict[int, int]]:
    """Locate a compiled 2.52 layout; never infer row numbers from rung numbers."""
    project_model(data)
    initial = data.index(b"<TypeBegin>\nFunction=Initial Value\n")
    marker = b"<DataEnd>\n"
    size_at = data.index(marker, initial) + len(marker) + 258
    size = int.from_bytes(data[size_at:size_at + 4], "little")
    start = size_at + 4
    end = start + size
    # Compiled projects have no pending segment edits before the step table.
    table = end + 2648
    count = int.from_bytes(data[table:table + 4], "little")
    table_end = table + 4 + count * STEP_ENTRY.size
    if (not size or size % ROW_BYTES or data[end:end + 4] != bytes(4)
            or not count or table_end > data.index(DEVICE_COMMENT)):
        raise DvpError("missing or unsupported compiled ladder layout")
    steps = {}
    for row, step in STEP_ENTRY.iter_unpack(data[table + 4:table_end]):
        if row > size // ROW_BYTES or step in steps:
            raise DvpError("invalid ladder row/step table")
        steps[step] = row
    return start, end, table_end, steps


def _rung_rows(steps: dict[int, int], rungs: list[dict]) -> list[int]:
    rows = []
    step = 0
    for rung in rungs:
        if step not in steps or (rows and steps[step] <= rows[-1]):
            raise DvpError(f"no distinct native ladder row for step {step}")
        rows.append(steps[step])
        step += len(encode(rung_il(rung)))
    return rows


def insert_segments(data: bytes, rungs: list[dict]) -> bytes:
    """Stage comment rows as pending edits. WPLSoft must regenerate the step table."""
    start, end, table_end, steps = _layout(data)
    if segment_comments(data) or b"<SegCmt>\n</SegCmt>" not in data:
        raise DvpError("expected a project without existing segments")
    rows = _rung_rows(steps, rungs)
    layout, index, text = bytearray(), bytearray(), bytearray()
    cursor = start
    for row, rung in zip(rows, rungs):
        comment = rung.get("comment")
        if not comment:
            continue
        pos = start + row * ROW_BYTES
        layout.extend(data[cursor:pos])
        cursor = pos
        target = len(layout) // ROW_BYTES
        layout.extend(struct.pack("<6s14xI6x6s24x", b"\x10<SMT>", len(comment), b"</SMT>"))
        index.extend(struct.pack("<II", target, target))
        text.extend(f"<{target}><Cnt={len(comment)}>\n{comment}".encode("ascii"))
    layout.extend(data[cursor:end])
    out = bytearray(data[:start])
    out[0x59] = 1  # native layout has uncompiled edits
    struct.pack_into("<I", out, start - 4, len(layout))
    out.extend(layout)
    out.extend(struct.pack("<I", len(index) // 8))
    out.extend(index)
    out.extend(data[end + 4:end + 2648])
    out.extend(bytes(4))
    out.extend(data[table_end:])
    return bytes(out).replace(b"<SegCmt>\n</SegCmt>", b"<SegCmt>\n" + text + b"</SegCmt>", 1)


def segments_match(data: bytes, rungs: list[dict]) -> bool:
    """Check both saved text and its placement relative to recompiled instructions."""
    start, _, _, steps = _layout(data)
    expected = []
    for row, rung in zip(_rung_rows(steps, rungs), rungs):
        if text := rung.get("comment"):
            pos = start + (row - 1) * ROW_BYTES
            if not row or data[pos:pos + 6] != b"\x10<SMT>" or data[pos + 30:pos + 36] != b"</SMT>":
                return False
            expected.append((row - 1, text))
    return segment_comments(data) == expected


def patch(data: bytes, il: list[Instr], notes: dict[str, str]) -> bytes:
    """Replace the program and set device comments (other comments kept).

    Use an empty project as `data`: the binary ladder-layout area between the
    text sections is left as it is, and WPLSoft rebuilds the ladder from the
    program words only when that area is empty. Saving through WPLSoft
    afterwards (wplsoft_gui) writes a matching layout."""
    key, capacity, _ = program_area(data)
    words = encode(il)
    if len(words) >= capacity:  # leave the unused-word sentinel for readback
        raise DvpError(f"program needs {len(words)} steps, the project holds {capacity}")
    words += [EMPTY] * (capacity - len(words))
    raw = b"".join(w.to_bytes(2, "little") for w in words)
    out = bytearray(data)
    out[PROGRAM_OFFSET: PROGRAM_OFFSET + len(raw)] = bytes(b ^ key for b in raw)
    out = bytes(out)

    start = out.index(DEVICE_COMMENT) + len(DEVICE_COMMENT)
    end = out.index(b"<DataEnd>", start)
    kept = [line for line in out[start:end].split(b"\n")
            if line and line.partition(b"$&")[0].decode("latin-1") not in notes]
    ours = [f"{a}$&{t}".encode("ascii") for a, t in notes.items()]
    body = b"".join(line + b"\n" for line in ours + kept)
    return out[:start] + body + out[end:]
