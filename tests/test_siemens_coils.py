"""The router refuses TIA Portal ladder files that write one coil twice, and reports them after a compile."""
import json
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from multiplc.backend import BackendError, BackendSpec, local_path  # noqa: E402
from multiplc.router import Router  # noqa: E402
from multiplc.siemens_coils import duplicate_coils  # noqa: E402

# Same tool names and reply shapes as the external TIA Portal backend.
FAKE = textwrap.dedent('''
    import json, os, shutil, sys
    folder = os.environ["FOLDER"]
    names = ["ImportFromDocuments", "ImportBlocksFromDocuments", "ScaffoldProject", "CompileAndDiagnosePlc", "CallTool"]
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
            out = {"message": "done"}
            if name == "CompileAndDiagnosePlc":
                out = {"state": "Success", "errorCount": int(os.environ.get("ERRORS", 0)), "warningCount": 0}
            elif name == "ExportBlocksAsDocuments":
                assert args["softwarePath"] == "PLC_1"
                for f in os.listdir(folder):
                    shutil.copy(os.path.join(folder, f), args["exportPath"])
            else:
                open(os.environ["RAN"], "a").write(name + "\\n")
            r = {"content": [{"type": "text", "text": json.dumps(out)}], "isError": error}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
''')


def _block(*networks, name="FC_A", declarations=""):
    text = f'{{ S7_Optimized := "TRUE"; S7_Language := "LAD" }}\nFUNCTION "{name}" : Void\n{declarations}'
    for lines in networks:
        body = "\n".join(f"            {line}" for line in ([lines] if isinstance(lines, str) else lines))
        text += f'    {{ S7_Language := "LAD" }}\n    NETWORK\n        RUNG wire#powerrail\n{body}\n        END_RUNG\n    END_NETWORK\n'
    return text + "END_FUNCTION\n"


def _check(*networks, **options):
    return duplicate_coils([("FC_A", _block(*networks, **options))])


@pytest.fixture
def tia(tmp_path):
    script, ladder, ran = tmp_path / "fake.py", tmp_path / "ladder", tmp_path / "ran"
    script.write_text(FAKE)
    ladder.mkdir()
    routers = []

    def start(files, **env):
        for name, text in files.items():
            (ladder / f"{name}.s7dcl").write_text(text, encoding="utf-8-sig")
        router = Router([BackendSpec("tia", "siemens_", "siemens", "", sys.executable, (str(script),),
                                     env={"FOLDER": str(ladder), "RAN": str(ran), **env},
                                     proxy_tools=frozenset({"CallTool"}))])
        router.start({"name": "test", "version": "0"})
        routers.append(router)

        def call(tool, **arguments):
            result = router.call_tool({"name": "siemens_" + tool, "arguments": arguments})
            return result.get("isError", False), json.loads(result["content"][0]["text"])
        return call, str(ladder), ran
    yield start
    for router in routers:
        router.stop()


GOOD = _block('Coil( "S".X1 )', 'Coil( "S".X2 )')
BAD = _block('Coil( "S".X1 )', 'Coil( "S".X1 )', name="FC_B")
MESSAGE = ("Bad network 2: duplicate coil: S.X1 is already written by COIL in Bad network 1; "
           "a later network overrides an earlier one, so write it once")


def test_import_is_refused_before_the_backend_runs(tia):
    call, folder, ran = tia({"Good": GOOD, "Bad": BAD})
    failed, payload = call("ImportFromDocuments", importPath=folder, fileNameWithoutExtension="Bad")
    assert failed and payload["errors"] == [MESSAGE] and payload["imported"] is False and not ran.exists()
    assert call("ImportFromDocuments", importPath=folder, fileNameWithoutExtension="Good")[0] is False
    assert ran.read_text() == "ImportFromDocuments\n"


def test_batch_import_honours_the_name_filter_and_compares_files(tia):
    call, folder, ran = tia({"Good": GOOD, "Bad": BAD, "Other": _block('Coil( "S"."X2" )')})
    assert call("ImportBlocksFromDocuments", importPath=folder)[0]
    failed, payload = call("ImportBlocksFromDocuments", importPath=folder, regexName="^(Good|Other)$")
    assert failed and len(payload["errors"]) == 1 and "Other network 1" in payload["errors"][0]
    assert not ran.exists()
    assert call("ImportBlocksFromDocuments", importPath=folder, regexName="^Good$")[0] is False


def test_scaffold_is_refused_for_its_ladder_documents(tia):
    call, folder, ran = tia({"Good": GOOD, "Bad": BAD})

    def spec(*names):
        return json.dumps({"projectName": "P", "ladDocs": [{"importPath": folder, "name": name} for name in names]})
    assert call("ScaffoldProject", spec=spec("Good", "Bad"))[0] and not ran.exists()
    assert call("ScaffoldProject", spec=spec("Good"))[0] is False
    assert call("ScaffoldProject", spec='{"projectName": "P"}')[0] is False


def test_the_proxy_tool_cannot_bypass_the_check(tia):
    call, folder, ran = tia({"Bad": BAD})
    arguments = json.dumps({"IMPORTPATH": folder, "filenamewithoutextension": "Bad"})
    failed, payload = call("CallTool", name=" importfromDocuments ", argumentsJson=arguments)
    assert failed and payload["errors"] == [MESSAGE] and not ran.exists()
    assert call("CallTool", name="GetState")[0] is False
    failed, payload = call("CallTool", name="compileandDiagnosePlc", argumentsJson='{"SoftwarePath": "PLC_1"}')
    assert not failed


@pytest.mark.parametrize("arguments", [
    {"fileNameWithoutExtension": "Missing"}, {"fileNameWithoutExtension": "Bad", "importPath": "relative"}, {},
])
def test_import_is_refused_when_the_file_cannot_be_read(tia, arguments):
    call, folder, ran = tia({"Bad": BAD})
    failed, payload = call("ImportFromDocuments", **({"importPath": folder} | arguments))
    assert failed and "could not read the ladder" in payload["error"] and not ran.exists()


def test_compile_reports_duplicates_across_blocks(tia):
    call, _, _ = tia({"A": _block('Coil( "S".X4 )'), "B": _block('Coil( "S".X4 )'), "S": 'DATA_BLOCK "S"\nEND_DATA_BLOCK'})
    failed, payload = call("CompileAndDiagnosePlc", softwarePath="PLC_1")
    assert not failed and payload["state"] == "Success"
    assert len(payload["duplicate_coils"]) == 1 and "S.X4 is already written by COIL in A network 1" in payload["duplicate_coils"][0]


def test_compile_reply_is_unchanged_without_duplicates_or_after_errors(tia):
    call, _, _ = tia({"A": GOOD})
    assert call("CompileAndDiagnosePlc", softwarePath="PLC_1")[1] == {"state": "Success", "errorCount": 0, "warningCount": 0}
    call, _, _ = tia({"A": BAD}, ERRORS="2")
    assert set(call("CompileAndDiagnosePlc", softwarePath="PLC_1")[1]) == {"state", "errorCount", "warningCount"}


def test_compile_says_when_the_check_could_not_run(tia):
    call, _, _ = tia({})
    assert "could not run" in call("CompileAndDiagnosePlc", softwarePath="PLC_1")[1]["duplicate_coils_note"]


# Coil spellings and TON{ ... } were exported by TIA Portal V20, TON( ... ) by V21. TOF and CTU are assumed to match.
@pytest.mark.parametrize("first, second", [
    ('Coil( "S".X1 )', 'Coil( "s"."x1" )'),
    ('Coil( "S".X1 )', 'I_Coil( "S".X1 )'),
    ('Coil( "S".X2 )', 'S_Coil( "S".X2 )'),
    ('R_Coil( "S".X2 )', 'Coil( "S".X2 )'),
    ('P_Coil(\n    Top => "S".X1, \n    Bottom := "S".X2\n)', 'Coil( "S".X1 )'),
    ('P_Coil( Top => "S".X1, Bottom := "S".X2 )', 'N_Coil( Top => "S".X1, Bottom := "S".X3 )'),
    ('S_SR( Top := "S".X1, R1 := "S".X2 )', 'S_RS( Top := "S".X1, S1 := "S".X2 )'),
    ('S_SR( Top := "S".X1, R1 := "S".X2 )', 'Coil( "S".X1 )'),
    ('Coil( #Run )', 'Coil( #run )'),
    ('Coil( "S".Bits[2] )', 'Coil( "S".Bits[2] )'),
    ('#tmr.TON( pt := T#1s, et => )', '#tmr.TON( pt := T#2s, et => )'),
    ('#tmr.TON{ time_type := Time }(\n    PT := T#1s, \n    ET =>  \n)', '#tmr.TON{ time_type := Time }( PT := T#2s, ET => )'),
    ('#ctr.CTU{ value_type := Int }( R := #r, PV := 3, CV => )', '#ctr.CTU{ value_type := Int }( R := #r, PV := 4, CV => )'),
    ('"T1_DB".TON( pt := T#1s, et => )', '"T1_DB".TOF( pt := T#2s, et => )'),
    ('Coil( "Lamp // red" )', 'Coil( "Lamp // red" )'),
])
def test_two_writers_are_rejected_in_either_order(first, second):
    for a, b in ((first, second), (second, first)):
        assert len(_check(a, b)) == 1
        assert len(_check([a, b])) == 1


@pytest.mark.parametrize("networks", [
    ['S_Coil( "S".X3 )', 'R_Coil( "S".X3 )', 'R_Coil( "S".X3 )'],
    ['S_SR( Top := "S".X1, R1 := "S".X2 )', 'R_Coil( "S".X1 )'],
    ['P_Coil( Top => "S".X1, Bottom := "S".E )', 'P_Coil( Top => "S".X2, Bottom := "S".E )'],
    ['Contact( "S".X1 )', 'I_Contact( "S".X1 )', 'Coil( "S".X1 )', 'Contact( "S".X1 )'],
    ['Coil( "S".Bits[1] )', 'Coil( "S".Bits[2] )', 'Coil( "S".Bits[#i] )', 'Coil( "S".Bits[#i] )'],
    ['#t1.TON( pt := T#1s, et => )', '#t2.TON( pt := T#1s, et => )', 'Contact( #t1.Q )'],
    ['Coil( "S".X1 ) // Coil( "S".X1 )', '(* Coil( "S".X1 ) *)', '"Coil"()'],
])
def test_valid_ladder_passes(networks):
    assert _check(*networks) == []


def test_temporaries_and_scl_networks_are_not_coils():
    declarations = '    VAR_TEMP\n        Work : Bool;\n        "My bit" { S7_X := "1" } : Bool;\n    END_VAR\n'
    assert _check("Coil( #Work )", "Coil( #Work )", 'Coil( #"My bit" )', 'Coil( #"My bit" )', declarations=declarations) == []
    assert len(_check("Coil( #Work )", "Coil( #Work )")) == 1
    scl = '    { S7_Language := "SCL" }\n    NETWORK\n        "S".X1 := "Coil"("S".X1);\n        Coil( "S".X1 );\n    END_NETWORK\n'
    source = _block('Coil( "S".X1 )').replace("END_FUNCTION", scl + "END_FUNCTION")
    assert duplicate_coils([("A", source)]) == []


def test_local_names_belong_to_their_block():
    block = _block("Coil( #Run )")
    assert duplicate_coils([("A", block), ("B", block)]) == []


def test_unreadable_coil_operand_is_an_error():
    with pytest.raises(BackendError, match="FC_A: cannot read the operand of Coil in network 1"):
        _check("Coil( ??? )")


def test_published_siemens_ladder_has_no_duplicate_coils():
    folders = {path.parent for path in (ROOT / "examples/siemens").rglob("*.s7dcl")}
    assert len(folders) >= 5
    for folder in folders:
        blocks = [(path.stem, path.read_text(encoding="utf-8-sig")) for path in sorted(folder.glob("*.s7dcl"))]
        assert duplicate_coils(blocks) == [], folder


@pytest.mark.skipif(sys.platform == "win32", reason="WSL paths")
def test_windows_paths_are_opened_through_wsl():
    assert local_path("C:\\a b\\c.s7dcl") == "/mnt/c/a b/c.s7dcl"
    assert local_path("D:/x") == "/mnt/d/x" and local_path("/tmp/x") == "/tmp/x"
