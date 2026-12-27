"""The router refuses to save Omron projects that write one coil twice."""
import json
import sys
import textwrap
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from multiplc import omron_coils  # noqa: E402
from multiplc.backend import BackendSpec  # noqa: E402
from multiplc.omron_coils import duplicate_coils  # noqa: E402
from multiplc.router import Router  # noqa: E402

# Same tool names and reply shapes as the external CX-Programmer backend.
FAKE = textwrap.dedent('''
    import json, os, sys, time
    state = json.loads(os.environ["STATE"])
    names = ["project_summary", "search_project", "list_symbols", "insert_rung", "commit_project"]
    for line in sys.stdin:
        m = json.loads(line)
        if "id" not in m:
            continue
        error = False
        if m["method"] == "initialize":
            r = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "f", "version": "1"}}
        elif m["method"] == "tools/list":
            r = {"tools": [{"name": n, "description": n, "inputSchema": {"type": "object"}} for n in names]}
        else:
            name, args = m["params"]["name"], m["params"]["arguments"]
            rungs = state["rungs"]
            if name == state.get("fail"):
                out, error = {"error": "cannot read"}, True
            elif name == "project_summary":
                own = sum(x["program"] == "Main" for x in rungs)
                out = {"program": "Main", "sections": [{"name": "S", "rung_count": own + state.get("hidden", 0)}]}
            elif name == "search_project":
                assert args == {"query": " ", "result_type": "rung"}
                out = rungs
            elif name == "list_symbols":
                out = state.get(args["scope"], [])
            elif name == "insert_rung":
                rungs.append({"program": "Main", "section": "S", "index": len(rungs), "instructions": args["instructions"]})
                out = {"ok": True}
            else:
                open(os.environ["SAVED"], "a").write(json.dumps(args))
                out = {"ok": True}
            r = {"content": [{"type": "text", "text": json.dumps(out)}], "isError": error}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
''')


def _rungs(*rungs, program="Main"):
    return [{"program": program, "section": "S", "index": i, "instructions": list(lines)}
            for i, lines in enumerate(rungs)]


@pytest.fixture
def omron(tmp_path):
    script, saved = tmp_path / "fake.py", tmp_path / "saved.json"
    script.write_text(FAKE)
    routers = []

    def start(**state):
        router = Router([BackendSpec("cx", "omron_", "omron", "", sys.executable, (str(script),),
                                     env={"STATE": json.dumps(state), "SAVED": str(saved)})])
        router.start({"name": "test", "version": "0"})
        routers.append(router)

        def call(tool, **arguments):
            result = router.call_tool({"name": "omron_" + tool, "arguments": arguments})
            return result.get("isError", False), json.loads(result["content"][0]["text"])
        return call, saved
    yield start
    for router in routers:
        router.stop()


def test_commit_is_refused_until_the_duplicate_is_gone(omron):
    call, saved = omron(rungs=_rungs(["LD 0.00", "OUT 100.00"], ["LD 0.01", "OUT 100.01"]))
    assert call("commit_project", backup=True) == (False, {"ok": True})
    assert json.loads(saved.read_text()) == {"backup": True}
    saved.unlink()
    assert call("insert_rung", instructions=["LD 0.02", "OUT 100.00"])[0] is False
    failed, payload = call("commit_project")
    assert failed and payload["saved"] is False and not saved.exists()
    assert payload["errors"] == [
        "Main/S rung 2: duplicate coil: 100.00 is already written by OUT in Main/S rung 0 (counted from 0); "
        "a later rung overrides an earlier one, so write it once"]


@pytest.mark.parametrize("state", [
    {"fail": "project_summary"}, {"fail": "search_project"}, {"fail": "list_symbols"}, {"hidden": 1},
    {"global": [{"name": "NO_ADDRESS"}]},
])
def test_commit_is_refused_when_the_project_cannot_be_read_completely(omron, state):
    call, saved = omron(rungs=_rungs(["LD 0.00", "OUT 100.00"]), **state)
    failed, payload = call("commit_project")
    assert failed and "could not read the project" in payload["error"] and not saved.exists()


def test_symbol_and_address_of_one_bit_are_the_same_coil(omron):
    call, saved = omron(rungs=_rungs(["LD 0.00", "OUT Lamp"], ["LD 0.01", "OUT 100.00"], ["LD 0.02", "SET Aux"]),
                        **{"global": [{"name": "LAMP", "address": "100.00"}],
                           "local": [{"name": "aux", "address": "CIO100.00"}]})
    failed, payload = call("commit_project")
    assert failed and not saved.exists()
    assert [e.split(":")[0] for e in payload["errors"]] == ["Main/S rung 1", "Main/S rung 2"]
    assert "100.00 (AUX)" in payload["errors"][1]


def test_parallel_edit_waits_until_the_checked_project_is_saved(omron, monkeypatch):
    call, saved = omron(rungs=_rungs(["LD 0.00", "OUT 100.00"]))
    check = omron_coils.check_project
    order = []

    def edit():
        call("insert_rung", instructions=["LD 0.01", "OUT 100.00"])
        order.append(saved.exists())
    worker = threading.Thread(target=edit)

    def check_then_edit(backend):
        errors = check(backend)
        worker.start()
        worker.join(0.3)
        return errors
    monkeypatch.setattr(omron_coils, "check_project", check_then_edit)
    assert call("commit_project")[0] is False
    worker.join(10)
    assert order == [True]


@pytest.mark.parametrize("first, second", [
    ("OUT 100.00", "OUT CIO100.0"),
    ("OUT 0100.05", "!OUTNOT 100.05"),
    ("OUT W2.00", "OUT NOT w002.00"),
    ("OUT W2.00", "@SET W2.00"),
    ("RSET W2.00", "OUT W2.00"),
    ("KEEP(011) H0.10", "KEEP H0.10"),
    ("KEEP(011) H0.10", "OUT H0.10"),
    ("DIFU(013) W0.06", "DIFD(014) W0.06"),
    ("OUT E1_100.05", "OUT E1_0100.05"),
    ("TIM 0001 #0010", "TIMHX(551) 1 &5"),
    ("TIM T0001 #0010", "TTIM(087) 001 D0"),
    ("CNT 0002 #0010", "CNTR(012) 2 #5"),
    ("OUT SOME_FB_BIT", "OUT Some_Fb_Bit"),
])
def test_two_writers_are_rejected_in_either_order(first, second):
    for a, b in ((first, second), (second, first)):
        assert len(duplicate_coils(_rungs(["LD 0.00", a], ["LD 0.01", b]), {})) == 1
        assert len(duplicate_coils(_rungs(["LD 0.00", a, b]), {})) == 1


@pytest.mark.parametrize("lines", [
    ["SET W2.00", "RSET W2.00", "@RSET W2.00", "SET W2.00"],
    ["SET W2.00", "KEEP(011) W2.00", "RSET W2.00"],
    ["TIM 0001 #0010", "CNT 0001 #0010", "CNR(545) T0001 T0001", "LD T0001"],
    ["OUT TR0", "OUT TR0", "OUT tr1"],
    ["OUT ,IR0", "OUT ,IR0"],
    ["OUT 100.00", "OUT W100.00", "OUT 100.10", "OUT 10.00", "OUT E1_100.00", "OUT E2_100.00"],
    ["MOV(021) #0 D0", "MOV(021) #1 D0"],
    ["LD 100.00", "AND 100.00", "OUT 100.00", "'OUT 100.00", "END(001)"],
])
def test_valid_programs_pass(lines):
    assert duplicate_coils(_rungs(*([line] for line in lines)), {}) == []


def test_second_keep_is_found_after_a_set():
    assert len(duplicate_coils(_rungs(["SET W0.00"], ["KEEP(011) W0.00"], ["KEEP(011) W0.00"]), {})) == 1


def test_programs_share_addresses_but_not_unknown_names():
    rungs = _rungs(["OUT 100.00"], ["OUT Local"]) + _rungs(["OUT 100.00"], ["OUT Local"], program="Second")
    error, = duplicate_coils(rungs, {})
    assert error.startswith("Second/S rung 0") and "Main/S rung 0" in error


def test_published_omron_programs_have_no_duplicate_coils():
    checked = 0
    for path in sorted((ROOT / "examples/omron").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("sections"), list) or "cpu" not in data:
            continue
        rungs = [{"program": "Main", "section": s["name"], "index": i, "instructions": r["instructions"]}
                 for s in data["sections"] for i, r in enumerate(s["rungs"])]
        assert duplicate_coils(rungs, {}) == [], path
        checked += bool(rungs)
    assert checked >= 28
