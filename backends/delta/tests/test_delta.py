"""Delta backend: validation, IL generation, DVP word codec and .dvp patching."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from delta_mcp import dvp, server  # noqa: E402
from delta_mcp.il import decode, device_notes, encode, expected_il, il_text, parse_il_line, validate  # noqa: E402

TEMPLATE = server.TEMPLATES / "SS2.dvp"


def c(addr, kind="NO", **kw):
    return {"kind": kind, "args": [addr], **kw}


CONVEYOR = [
    {"comment": "Run request", "elements": [{"branch": [[c("X0", note="Start PB")], [c("M0")]]},
                                            c("X1", "NC", note="Stop PB"), c("X2", "NC", note="E-stop"),
                                            {"kind": "OUT", "args": ["M0"]}]},
    {"elements": [c("M0"), {"kind": "TMR", "args": ["T0", "K30"]}]},
    {"elements": [c("M0"), c("T0", "NC"), {"kind": "OUT", "args": ["Y1"], "note": "Warning horn"}]},
    {"elements": [c("M0"), c("T0"), {"kind": "OUT", "args": ["Y0"], "note": "Conveyor motor"}]},
    {"elements": [c("X3"), c("Y0"), {"kind": "CNT", "args": ["C0", "K10"]}]},
    {"elements": [c("X4"), {"kind": "RST", "args": ["C0"]}]},
    {"elements": [c("C0"), {"kind": "OUT", "args": ["Y2"]}]},
]
CONVEYOR_IL = ["LD X0", "OR M0", "ANI X1", "ANI X2", "OUT M0", "LD M0", "TMR T0 K30", "LD M0", "ANI T0",
               "OUT Y1", "LD M0", "AND T0", "OUT Y0", "LD X3", "AND Y0", "CNT C0 K10", "LD X4", "RST C0",
               "LD C0", "OUT Y2", "END"]
# Program words WPLSoft 2.52 saved for CONVEYOR_IL (entered in Instruction List mode, DVP-SS2)
CONVEYOR_WORDS = [0x2400, 0x6800, 0x5401, 0x5402, 0xC800, 0x2800, 0x0003, 0x8100, 0x801E, 0x8000,
                  0x2800, 0x5600, 0xC501, 0x2800, 0x4600, 0xC500, 0x2403, 0x4500, 0x0005, 0x8300,
                  0x800A, 0x8000, 0x2404, 0x0007, 0x8600, 0x840E, 0x2E00, 0xC502, 0x000F]

# Further words copied from WPLSoft (Edit > Copy, clipboard format CF_INST)
OBSERVED = {
    "LD X7": [0x2407], "LD X10": [0x2408], "LD X377": [0x24FF], "LDI Y17": [0x350F], "LD Y377": [0x25FF],
    "LD M255": [0x28FF], "LD M256": [0x2900], "LD M1000": [0x2BE8], "LD M1535": [0x2DFF],
    "LD M1536": [0x0202, 0x8400, 0x8010], "LD M4095": [0x0202, 0x84FF, 0x8019],
    "OUT M2000": [0x020C, 0x84D0, 0x8011], "LDI M2000": [0x0203, 0x84D0, 0x8011],
    "SET M2000": [0x020D, 0x84D0, 0x8011], "RST M2000": [0x0007, 0x84D0, 0x8011],
    "LD S0": [0x2000], "LD S1023": [0x23FF], "LD T255": [0x26FF], "LD C199": [0x2EC7], "LD T199": [0x26C7],
    "ORI X1": [0x7401], "ORB": [0xFFF9], "ANB": [0xFFF8], "MPS": [0xFFFA], "MRD": [0xFFFB], "MPP": [0xFFFC],
    "SET Y0": [0xD500], "SET S3": [0xD003], "RST Y0": [0x0007, 0x8400, 0x8005], "RST S9": [0x0007, 0x8409, 0x8000],
    "RST T0": [0x0007, 0x8600, 0x8206], "RST T200": [0x0007, 0x86C8, 0x8206],
    "RST C199": [0x0007, 0x86C7, 0x840E], "OUT S7": [0xC007],
    "TMR T200 K32767": [0x0003, 0x81C8, 0x80FF, 0x807F], "CNT C199 K32767": [0x0005, 0x83C7, 0x80FF, 0x807F],
    "OUT Y377": [0xC5FF],
    # WPLSoft 2.52, ES2, entered in Instruction List mode and saved.
    "LDP X0": [0x0101, 0x8400, 0x8004], "LDF Y3": [0x0102, 0x8403, 0x8005],
    "ANDP M1536": [0x0103, 0x8400, 0x8010], "ANDF M10": [0x0104, 0x840A, 0x8008],
    "ORP X10": [0x0105, 0x8408, 0x8004], "ORF S7": [0x0106, 0x8407, 0x8000],
    "LD= D0 K5": [0x01D0, 0x8600, 0x8600, 0x8005, 0x8000],
    "AND<> D100 D0": [0x01E8, 0x86C8, 0x8600, 0x8600, 0x8600],
    "OR<= D5 K6": [0x01FA, 0x860A, 0x8600, 0x8006, 0x8000],
    "MOV K-12 D0": [0x0028, 0x80F4, 0x80FF, 0x8600, 0x8600],
    "MOV D9999 D4999": [0x0028, 0x861E, 0x864E, 0x860E, 0x8627],
    "ADD D100 K200 D12": [0x0038, 0x86C8, 0x8600, 0x80C8, 0x8000, 0x8618, 0x8600],
    "SUB D1 D2 D100": [0x003A, 0x8602, 0x8600, 0x8604, 0x8600, 0x86C8, 0x8600],
    "MUL D7 K100 D20": [0x003C, 0x860E, 0x8600, 0x8064, 0x8000, 0x8628, 0x8600],
    "DIV D20 K5 D30": [0x003E, 0x8628, 0x8600, 0x8005, 0x8000, 0x863C, 0x8600],
}


def test_conveyor_il_and_words_match_wplsoft():
    assert validate(CONVEYOR) == []
    il = expected_il(CONVEYOR)
    assert il_text(il) == CONVEYOR_IL
    assert encode(il) == CONVEYOR_WORDS
    assert il_text(decode(CONVEYOR_WORDS + [0xFFFF])) == CONVEYOR_IL


@pytest.mark.parametrize("line, words", sorted(OBSERVED.items()))
def test_observed_encodings_round_trip(line, words):
    assert encode([parse_il_line(line)]) == words
    assert il_text(decode(words)) == [line]


def test_decode_marks_unknown_words():
    assert decode([0x0101, 0x000F]) == [("?", ("0x0101",)), ("END", ())]


def test_nested_branch_il():
    rung = {"elements": [{"branch": [[c("X0"), c("X1")], [c("M0"), {"branch": [[c("X2")], [c("X3")]]}]]},
                         c("X4"), {"kind": "OUT", "args": ["Y0"]}]}
    assert il_text(expected_il([rung])) == ["LD X0", "AND X1", "LD M0", "LD X2", "OR X3", "ANB", "ORB",
                                            "AND X4", "OUT Y0", "END"]


@pytest.mark.parametrize("rung, fragment", [
    ({"elements": [c("X0")]}, "at least one contact and one output"),
    ({"elements": [c("X8"), {"kind": "OUT", "args": ["Y0"]}]}, "octal"),
    ({"elements": [c("X0"), {"kind": "OUT", "args": ["X1"]}]}, "Y, M or S"),
    ({"elements": [c("X0"), {"kind": "OUT", "args": ["M4096"]}]}, "out of range"),
    ({"elements": [c("X0"), {"kind": "TMR", "args": ["C0", "K3"]}]}, "needs a T device"),
    ({"elements": [c("X0"), {"kind": "TMR", "args": ["T0", "30"]}]}, "K1..K32767"),
    ({"elements": [c("X0"), {"kind": "CNT", "args": ["C200", "K3"]}]}, "16-bit"),
    ({"elements": [c("D0"), {"kind": "OUT", "args": ["Y0"]}]}, "not a DVP bit address"),
    ({"elements": [{"kind": "OUT", "args": ["Y0"]}, c("X0")]}, "last element"),
    ({"elements": [{"branch": [[c("X0")]]}, {"kind": "OUT", "args": ["Y0"]}]}, "two legs"),
    ({"elements": [c("X0", note="a$&b"), {"kind": "OUT", "args": ["Y0"]}]}, "'$&'"),
])
def test_validate_rejects(rung, fragment):
    messages = [f.message for f in validate([rung])]
    assert any(fragment in m for m in messages), messages


def out(kind, *args):
    return {"elements": [c("X0"), {"kind": kind, "args": list(args)}]}


@pytest.mark.parametrize("first, second, device", [
    (out("OUT", "Y0"), out("OUT", "Y0"), "Y0"),
    (out("OUT", "Y10"), out("OUT", "Y010"), "Y10"),
    (out("OUT", "M5"), out("SET", "M5"), "M5"),
    (out("RST", "Y1"), out("OUT", "Y1"), "Y1"),
    (out("TMR", "T0", "K30"), out("TMR", "T0", "K50"), "T0"),
    (out("CNT", "C0", "K5"), out("CNT", "C0", "K5"), "C0"),
])
def test_duplicate_coil_names_both_rungs(first, second, device):
    findings = validate([first, out("OUT", "Y7"), second])
    assert [(f.level, f.rung) for f in findings] == [("error", 2)]
    assert f"{device} is already written by {first['elements'][-1]['kind']} in rung 0" in findings[0].message


def test_set_reset_and_timer_counter_resets_are_not_duplicate_coils():
    assert validate([out("SET", "M0"), out("SET", "M0"), out("RST", "M0"), out("RST", "M0"),
                     out("TMR", "T0", "K30"), out("RST", "T0"), out("RST", "C0"), out("CNT", "C0", "K5"),
                     out("MOV", "K1", "D0"), out("MOV", "K2", "D0"), out("OUT", "Y0"), out("OUT", "M1")]) == []


def test_duplicate_coil_is_never_written(tmp_path):
    s = server.Server(None, None, True)
    path = tmp_path / "a.dvp"
    s.call("new_project", {"path": str(path)})
    original = path.read_bytes()
    rungs = [*CONVEYOR[:-1], {"elements": [c("C0"), {"kind": "OUT", "args": ["Y0"]}]}]
    checked = s.call("validate", {"rungs": rungs})
    assert checked["ok"] is False and checked["expected_il"] is None and checked["findings"][0]["rung"] == 6
    assert s.call("write_ladder", {"path": str(path), "rungs": rungs})["written"] is False
    assert path.read_bytes() == original


def test_patch_template_round_trip():
    data = TEMPLATE.read_bytes()
    assert dvp.read_il(data) == []
    notes = device_notes(CONVEYOR, {"X4": "Reset"})
    out = dvp.patch(data, expected_il(CONVEYOR), notes)
    assert il_text(dvp.read_il(out)) == CONVEYOR_IL
    assert dvp.program_area(out)[1] == dvp.program_area(data)[1] == 7920
    comments = dvp.device_comments(out)
    assert comments["X0"] == "Start PB" and comments["X4"] == "Reset" and comments["Y0"] == "Conveyor motor"
    assert not any(a.startswith(("M1", "D1")) for a in comments)  # template carries no vendor preset texts
    assert out[:0x100] == data[:0x100] and out.endswith(b"<PrjectEnd>\n")


def test_patch_rejects_oversized_program():
    with pytest.raises(dvp.DvpError):
        dvp.patch(TEMPLATE.read_bytes(), [("LD", ("X0",))] * 7921, {})


def test_segment_comment_parse():
    data = b"x<DataEnd>\n<SegCmt>\n<0><Cnt=19>\nRun request seal-in<3><Cnt=11>\nStart delay</SegCmt>\n"
    assert dvp.segment_comments(data) == [(0, "Run request seal-in"), (3, "Start delay")]


def test_server_write_requires_flag_and_validates(tmp_path):
    off = server.Server(None, None, allow_write=False)
    with pytest.raises(PermissionError):
        off.call("new_project", {"path": str(tmp_path / "a.dvp")})
    on = server.Server(None, None, allow_write=True)
    made = on.call("new_project", {"path": str(tmp_path / "a.dvp")})
    with pytest.raises(FileExistsError):
        on.call("new_project", {"path": made["path"]})
    bad = on.call("write_ladder", {"path": made["path"], "rungs": [{"elements": [c("X0")]}]})
    assert bad["written"] is False and bad["findings"]
    good = on.call("validate", {"rungs": CONVEYOR})
    assert good["ok"] and good["expected_il"] == CONVEYOR_IL
    assert on.call("read_il", {"path": made["path"]})["il"] == []
    with pytest.raises(RuntimeError):  # GUI step needs --gui-python
        on.call("write_ladder", {"path": made["path"], "rungs": CONVEYOR})
    assert dvp.read_il(Path(made["path"]).read_bytes()) == []
    assert on.call("list_templates", {})["templates"] == ["ES2", "SS2"]


@pytest.mark.parametrize("op,args", [
    ("DIV", ["D5", "K-0", "D20"]), ("DIV", ["D5", "D4", "D20"]),
    ("DIV", ["D5", "K1", "D999"]), ("MUL", ["K3", "D1", "D4999"]),
    ("MOV", ["D5000", "D2"]), ("ADD", ["D1", "K32768", "D0"]),
    ("SUB", ["K-32769", "K1", "D1"]), ("MOV", ["D0", "K2"]), ("MOV", ["D1000", "D1"]),
])
def test_word_operands_rejected_before_native_write(op, args):
    assert validate([{"elements": [c("X1"), {"kind": op, "args": args}]}])


def test_guard_cannot_be_bypassed_by_or_leg():
    guard = {"kind": "NE", "args": ["D4", "K0"]}
    div = {"kind": "DIV", "args": ["D0", "D4", "D4998"]}
    assert validate([{"elements": [{"branch": [[guard], [c("M0")]]}, div]}])
    assert not validate([{"elements": [guard, div]}])


def test_es2_register_limit_and_notes():
    op = {"kind": "MOV", "args": ["K-32768", "D9999"], "note": "Sample"}
    rungs = [{"elements": [c("X0", "LDP"), op]}]
    assert validate(rungs, model="SS2")
    assert not validate(rungs, model="ES2")
    assert device_notes(rungs, {}) == {"D9999": "Sample"}
    assert il_text(decode(encode(expected_il(rungs)))) == ["LDP X0", "MOV K-32768 D9999", "END"]
    assert validate(rungs, {"D10000": "Invalid"}, model="ES2")


def test_model_and_overwrite_are_explicit(tmp_path):
    s = server.Server(None, None, True)
    path = tmp_path / "active.dvp"
    with pytest.raises(ValueError):
        s.call("new_project", {"path": str(path), "template": "../templates/SS2"})
    s.call("new_project", {"path": str(path), "template": "ES2"})
    original = path.read_bytes()
    assert dvp.program_area(original)[1] == 15872 and not dvp.device_comments(original)
    assert not s.call("write_ladder", {"path": str(path), "model": "SS2", "rungs": CONVEYOR})["ok"]
    populated = dvp.patch(original, expected_il(CONVEYOR), {})
    path.write_bytes(populated)
    with pytest.raises(FileExistsError):
        s.call("write_ladder", {"path": str(path), "rungs": CONVEYOR})
    assert path.read_bytes() == populated


def test_native_es2_branches_and_segment_placement():
    case = Path(__file__).resolve().parents[3] / "examples/delta/08-es2-batch-progress"
    req = json.loads((case / "request.json").read_text())
    saved = (case / "native/ES2Batch.dvp").read_bytes()
    assert dvp.project_model(saved) == "ES2"
    assert dvp.read_il(saved) == expected_il(req["rungs"])
    assert dvp.device_comments(saved) == req["aliases"]
    assert dvp.segments_match(saved, req["rungs"])
    assert not dvp.segments_match(saved.replace(b"<SMT>", b"<BAD>", 1), req["rungs"])
    assert not dvp.segments_match(saved.replace(b"five-part", b"nine-part"), req["rungs"])


def test_reject_invalid_comment_delimiters_and_truncation():
    for text in ("</SegCmt>", "<DataEnd>", "a" * 61):
        assert validate([dict(CONVEYOR[0], comment=text)])
    with pytest.raises(dvp.DvpError):
        dvp.segment_comments(b"<SegCmt>\n<0><Cnt=3>\nab</SegCmt>")


def test_win_path():
    assert server._win_path("/mnt/d/A B/c.dvp") == "D:\\A B\\c.dvp"
    assert server._win_path("D:\\x.dvp") == "D:\\x.dvp"
