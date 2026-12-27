"""The router reports duplicate coils in GX Works2 ladder and refuses to import them."""
import json
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from multiplc.backend import BackendSpec  # noqa: E402
from multiplc.mitsubishi_coils import duplicate_coils  # noqa: E402
from multiplc.router import Router  # noqa: E402

# Same tool names and reply shapes as GXWorks Agent.
FAKE = textwrap.dedent('''
    import json, os, sys
    state = json.loads(os.environ["STATE"])
    folder = os.environ["FOLDER"]
    names = ["create_program_candidate", "get_project_artifacts", "import_current_program_to_gxworks2"]
    for line in sys.stdin:
        m = json.loads(line)
        if "id" not in m:
            continue
        if m["method"] == "initialize":
            r = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "f", "version": "1"}}
        elif m["method"] == "tools/list":
            r = {"tools": [{"name": n, "description": n, "inputSchema": {"type": "object"}} for n in names]}
        else:
            name, args = m["params"]["name"], m["params"]["arguments"]
            path = os.path.join(folder, "program.ir.json")
            if name == "create_program_candidate":
                json.dump({"networks": args["networks"]}, open(path, "w"))
                data = {"version_id": "v0001"} if not state.get("pending") else {"proposal_id": "p"}
            elif name == "get_project_artifacts":
                data = {"version_id": state.get("selected", "v0001"),
                        "artifacts": [{"id": "ir", "available": True, "path": state.get("path", path)}] if not state.get("no_ir") else []}
            else:
                open(os.path.join(folder, "imported"), "w").close()
                data = {}
            out = {"ok": True, "tool": name, "data": data}
            r = {"content": [{"type": "text", "text": json.dumps(out)}], "structuredContent": out}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
''')


def _networks(*rows):
    out = []
    for i, lines in enumerate(rows, 1):
        lines = [lines] if isinstance(lines, str) else lines
        out.append({"id": f"N{i:04d}", "instructions": [{"op": x.split()[0], "args": x.split()[1:]} for x in lines]})
    return out


@pytest.fixture
def gx(tmp_path):
    script = tmp_path / "fake.py"
    script.write_text(FAKE)
    routers = []

    def start(**state):
        router = Router([BackendSpec("gx", "mitsubishi_", "mitsubishi", "", sys.executable, (str(script),),
                                     env={"STATE": json.dumps(state), "FOLDER": str(tmp_path)})])
        router.start({"name": "test", "version": "0"})
        routers.append(router)

        def call(tool, **arguments):
            result = router.call_tool({"name": "mitsubishi_" + tool, "arguments": arguments})
            payload = json.loads(result["content"][0]["text"])
            assert result.get("structuredContent", payload) == payload
            return result.get("isError", False), payload
        return call, tmp_path / "imported"
    yield start
    for router in routers:
        router.stop()


def test_duplicate_is_reported_with_the_save_and_blocks_the_import(gx):
    call, imported = gx()
    failed, saved = call("create_program_candidate", networks=_networks(["LD X0", "OUT Y0"], ["LD X1", "OUT Y000"]))
    expected = ["N0002: duplicate coil: Y0 is already written by OUT in N0001; "
                "a later network overrides an earlier one, so write it once"]
    assert not failed and saved["data"]["version_id"] == "v0001"
    assert saved["data"]["duplicate_coils"] == expected
    assert call("get_project_artifacts")[1]["data"]["duplicate_coils"] == expected
    failed, refused = call("import_current_program_to_gxworks2")
    assert failed and refused["errors"] == expected and refused["imported"] is False and not imported.exists()
    _, fixed = call("create_program_candidate", networks=_networks(["LD X0", "OR X1", "OUT Y0"]))
    assert fixed["data"] == {"version_id": "v0001"}
    assert call("import_current_program_to_gxworks2")[0] is False and imported.exists()


@pytest.mark.parametrize("state", [{"no_ir": True}, {"path": "missing.json"}])
def test_import_is_refused_when_the_ladder_cannot_be_read(gx, state):
    call, imported = gx(**state)
    failed, payload = call("import_current_program_to_gxworks2")
    assert failed and "could not run" in payload["error"] and not imported.exists()


def test_save_result_never_reports_another_or_pending_version(gx):
    duplicate = _networks("OUT Y0", "OUT Y0")
    call, _ = gx(selected="v0009")
    data = call("create_program_candidate", networks=duplicate)[1]["data"]
    assert "duplicate_coils" not in data and "v0009 is selected" in data["duplicate_coils_note"]
    call, _ = gx(pending=True)
    assert call("create_program_candidate", networks=duplicate)[1]["data"] == {"proposal_id": "p"}


@pytest.mark.parametrize("first, second", [
    ("OUT Y0", "OUT Y000"), ("OUT M10", "SET M10"), ("RST M10", "OUT M10"), ("OUT M1", "PLS M1"),
    ("PLS M1", "PLF M1"), ("OUT M1", "ALTP M1"), ("OUT T0 K10", "OUT T000 K20"), ("OUT C1 K3", "OUT C1 K3"),
    ("OUT YA0", "OUT Y0A0"), ("OUT D0.5", "OUT D0.5"), ("OUTH T1 K5", "OUT T1 K5"), ("OUT Motor", "OUT MOTOR"),
])
def test_two_writers_are_rejected_in_either_order(first, second):
    for a, b in ((first, second), (second, first)):
        assert len(duplicate_coils(_networks(a, b))) == 1
        assert len(duplicate_coils(_networks([a, b]))) == 1


@pytest.mark.parametrize("rows", [
    ["SET M0", "RST M0", "SET M0", "ALTP M0"],
    ["OUT T0 K10", "RST T0", "OUT C0 K5", "RST C0", "RST C0", "LD T0"],
    ["OUT Y0Z0", "OUT Y0Z0"],
    ["OUT Y1", "OUT Y10", "OUT M1", "OUT SM1", "OUT S1"],
    ["MOV K1 D0", "MOV K2 D0", "RST D0"],
    ["STL S20", "OUT Y0", "OUT T0 K10", "STL S21", "OUT Y0", "OUT T0 K10", "RET"],
])
def test_valid_programs_pass(rows):
    assert duplicate_coils(_networks(*rows)) == []


def test_published_gx_works2_ladders_have_no_duplicate_coils():
    paths = sorted((ROOT / "examples/mitsubishi").glob("*/native/readback.json"))
    assert len(paths) >= 3
    for path in paths:
        networks = json.loads(path.read_text(encoding="utf-8"))["networks"]
        assert duplicate_coils([{"id": n["id"], "instructions": n["raw_instructions"]} for n in networks]) == [], path


def test_step_ladder_exception_ends_at_the_same_step_and_at_ret():
    assert len(duplicate_coils(_networks("STL S20", "OUT Y0", "OUT Y0"))) == 1
    error, = duplicate_coils(_networks("STL S20", "OUT Y0", "STL S21", "OUT Y0", "RET", "OUT Y0"))
    assert error.startswith("N0006")
