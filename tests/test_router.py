"""Router behaviour against fake stdio MCP backends."""
import io
import json
import sys
import textwrap
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from multiplc.__main__ import main  # noqa: E402
from multiplc.config import ConfigError, load_config  # noqa: E402
from multiplc.router import LIST_TOOL, Router, StdioServer  # noqa: E402

FAKE = textwrap.dedent('''
    import json, os, sys
    tools = [{"name": n, "description": n, "inputSchema": {"type": "object"}} for n in sys.argv[1].split(",")]
    pages = iter(json.loads(os.environ.get("FIXTURE_PAGES", "[]")))
    silent_calls = []
    cancelled = []
    held = {}
    barrier = None

    def respond(request_id, payload):
        result = {"content": [{"type": "text", "text": json.dumps(payload)}]}
        print(json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result}), flush=True)

    for line in sys.stdin:
        m = json.loads(line)
        if m["method"] == "notifications/cancelled":
            target = m["params"]["requestId"]
            cancelled.append(target)
            if target in held:
                respond(target, {"late": True})
                for key, label in held.items():
                    if key != target:
                        respond(key, {"survivor": label, "cancelled": held[target], "reason": m["params"].get("reason")})
                held.clear()
            continue
        if "id" not in m:
            continue
        if m["method"] == "initialize":
            r = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "fake", "version": "1"}}
            r.update(json.loads(os.environ.get("FIXTURE_INIT", "{}")))
        elif m["method"] == "tools/list":
            page = next(pages, None)
            if page is None:
                r = {"tools": tools}
            else:
                assert m["params"] == page["params"]
                r = page["result"]
        elif m["method"] == "tools/call":
            if m["params"]["name"] == "invalid":
                reply = json.loads(os.environ["FIXTURE_REPLY"])
                print(json.dumps({"jsonrpc": "2.0", "id": m["id"], **reply}), flush=True)
                continue
            if m["params"]["name"] in ("hold", "barrier"):
                if m["params"]["name"] == "hold":
                    held[m["id"]] = m["params"]["arguments"]["label"]
                else:
                    barrier = m["id"]
                if len(held) == 2 and barrier is not None:
                    respond(barrier, {"in_flight": sorted(held.values())})
                continue
            if m["params"]["name"] == "noisy":
                assert len(silent_calls) == 1 and cancelled == silent_calls
                for noise in [None, [], {"id": []}, {"id": float(m["id"])}, {"id": m["id"] - 1}]:
                    print(json.dumps({"jsonrpc": "2.0", **noise, "result": {"content": []}} if isinstance(noise, dict) else noise))
            if m["params"]["name"] == "silent":
                silent_calls.append(m["id"])
                continue
            if m["params"]["name"] == "boom":
                sys.exit(3)
            if m["params"]["name"] == "rpcfail":
                print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32602, "message": "bad args"}}), flush=True)
                continue
            r = {"content": [{"type": "text", "text": json.dumps({"called": m["params"]["name"], "args": m["params"].get("arguments")})}]}
        else:
            r = {}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
''')


@pytest.fixture
def config(tmp_path):
    fake = tmp_path / "fake.py"
    fake.write_text(FAKE)

    def make(backends):
        path = tmp_path / "config.json"
        path.write_text(json.dumps({"backends": backends}))
        return path

    def backend(vendor, tools, **extra):
        return {"vendor": vendor, "command": sys.executable, "args": [str(fake), ",".join(tools)], **extra}

    return make, backend


def _router(specs):
    router = Router(specs)
    router.start({"name": "test", "version": "0"})
    return router


def _payload(result):
    return json.loads(result["content"][0]["text"])


def test_tools_are_prefixed_and_routed_to_their_backend(config):
    make, backend = config
    router = _router(load_config(make({
        "gx": backend("mitsubishi", ["create_project", "list_projects"]),
        "tia": backend("siemens", ["Connect", "CompileSoftware"]),
    })))
    try:
        names = {tool["name"] for tool in router.list_tools()["tools"]}
        assert {"mitsubishi_create_project", "siemens_CompileSoftware", LIST_TOOL} <= names
        result = router.call_tool({"name": "siemens_CompileSoftware", "arguments": {"softwarePath": "PLC_1"}})
        assert _payload(result) == {"called": "CompileSoftware", "args": {"softwarePath": "PLC_1"}}
    finally:
        router.stop()


def test_live_plc_tools_are_hidden_and_blocked_through_call_tool(config):
    make, backend = config
    denied = ["DownloadToPlc", "GoOnline", "GoOffline"]
    router = _router(load_config(make({"tia": backend("siemens", [*denied, "CallTool", "Connect"])})))
    try:
        names = {tool["name"] for tool in router.list_tools()["tools"]}
        for name in denied:
            assert "siemens_" + name not in names
            assert router.call_tool({"name": "siemens_" + name})["isError"]
        for inner in [*denied, " gooffline ", "CallTool"]:
            blocked = router.call_tool({"name": "siemens_CallTool", "arguments": {"name": inner}})
            assert blocked["isError"] and "not exposed" in _payload(blocked)["error"]
        allowed = router.call_tool({"name": "siemens_CallTool", "arguments": {"name": "SetPlcTag"}})
        assert _payload(allowed)["called"] == "CallTool"
    finally:
        router.stop()


def test_allow_reenables_a_default_denied_tool(config):
    make, backend = config
    router = _router(load_config(make({"cx": backend("omron", ["delete_rung"], allow=["delete_rung"])})))
    try:
        assert "omron_delete_rung" in {tool["name"] for tool in router.list_tools()["tools"]}
    finally:
        router.stop()


def test_failed_backend_is_reported_and_others_keep_working(config):
    make, backend = config
    specs = load_config(make({
        "broken": {"vendor": "omron", "command": str(Path(sys.executable).with_name("does-not-exist"))},
        "gx": backend("mitsubishi", ["list_projects", "boom"]),
    }))
    router = _router(specs)
    try:
        status = {row["name"]: row for row in router.backend_status()["backends"]}
        assert status["broken"]["status"] == "error" and status["gx"]["status"] == "running"
        assert _payload(router.call_tool({"name": "mitsubishi_list_projects", "arguments": {}}))["called"] == "list_projects"
        crashed = router.call_tool({"name": "mitsubishi_boom", "arguments": {}})
        assert crashed["isError"] and "exited" in _payload(crashed)["error"]
    finally:
        router.stop()


def test_duplicate_prefix_and_unknown_vendor_are_rejected(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"backends": {"a": {"vendor": "omron", "command": "x"}, "b": {"vendor": "omron", "command": "y"}}}))
    with pytest.raises(ConfigError, match="prefix"):
        load_config(path)
    path.write_text(json.dumps({"backends": {"a": {"vendor": "rockwell", "command": "x"}}}))
    with pytest.raises(ConfigError, match="vendor"):
        load_config(path)


def test_disabled_backend_is_skipped(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"backends": {"gx3": {"enabled": False, "vendor": "mitsubishi", "command": "unsupported"},
                                             "cx": {"vendor": "omron", "command": "x"}}}))
    assert [spec.name for spec in load_config(path)] == ["cx"]


def test_stdio_server_passes_backend_rpc_errors_through(config):
    make, backend = config
    router = Router(load_config(make({"cx": backend("omron", ["rpcfail", "project_summary"])})))
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "omron_rpcfail", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 3, "method": "nope"},
    ]
    stdin = io.StringIO("".join(json.dumps(r) + "\n" for r in requests))
    stdout = io.StringIO()
    StdioServer(router, stdin, stdout).serve()
    replies = {m["id"]: m for m in map(json.loads, stdout.getvalue().splitlines())}
    assert replies[1]["result"]["serverInfo"]["name"] == "multi-plc-agent"
    assert replies[2]["error"] == {"code": -32602, "message": "bad args"}
    assert replies[3]["error"]["code"] == -32601


def test_ambiguous_routes_isolate_all_owners_but_not_other_backends(config):
    make, backend = config
    router = _router(load_config(make({
        "a": backend("delta", ["dia_build", "read"]),
        "b": backend("delta", ["build", "write"], prefix="delta_dia_"),
        "reserved": backend("omron", ["plc_backends"], prefix="list_"),
        "ok": backend("codesys", ["validate"]),
    })))
    try:
        rows = {r["name"]: r for r in router.backend_status()["backends"]}
        for name in ("a", "b", "reserved"):
            assert rows[name]["status"] == "error" and rows[name]["tools_exposed"] == 0
        assert "delta_dia_build" in rows["a"]["error"] and LIST_TOOL in rows["reserved"]["error"]
        assert router.call_tool({"name": "delta_dia_build"})["isError"]
        assert [t["name"] for t in router.list_tools()["tools"]] == [LIST_TOOL, "codesys_validate"]
        assert _payload(router.call_tool({"name": "codesys_validate"}))["called"] == "validate"
    finally:
        router.stop()


def _tool(name):
    return {"name": name, "inputSchema": {"type": "object"}}


def test_discovery_time_budget_does_not_reset_per_page(config, monkeypatch):
    make, backend = config
    pages = [{"params": {}, "result": {"tools": [_tool("first")], "nextCursor": "next"}}]
    clock = iter([0, 0, 1, 6])
    monkeypatch.setattr("multiplc.backend.monotonic", lambda: next(clock, 6))
    router = _router(load_config(make({
        "cx": backend("omron", ["unexpected"], start_timeout_s=5, env={"FIXTURE_PAGES": json.dumps(pages)}),
    })))
    try:
        row, = router.backend_status()["backends"]
        assert row["status"] == "error" and "timed out" in row["error"]
        assert row["tools_exposed"] == 0
    finally:
        router.stop()


def test_discovery_preserves_opaque_cursors_and_applies_deny_on_later_pages(config):
    make, backend = config
    pages = [
        {"params": {}, "result": {"tools": [_tool("read")], "nextCursor": ""}},
        {"params": {"cursor": ""}, "result": {"tools": [], "nextCursor": "a+/="}},
        {"params": {"cursor": "a+/="}, "result": {"tools": [_tool("verify"), _tool("delete_rung")]}},
    ]
    router = _router(load_config(make({"cx": backend("omron", ["unused"], env={"FIXTURE_PAGES": json.dumps(pages)})})))
    try:
        assert [t["name"] for t in router.list_tools()["tools"]] == [LIST_TOOL, "omron_read", "omron_verify"]
        assert _payload(router.call_tool({"name": "omron_verify"}))["called"] == "verify"
        assert router.call_tool({"name": "omron_delete_rung"})["isError"]
    finally:
        router.stop()


@pytest.mark.parametrize("last", [
    {}, {"tools": None}, {"tools": [{}]}, {"tools": [{"name": "no_schema"}]},
    {"tools": [_tool("first")]}, {"tools": [], "nextCursor": 42}, {"tools": [], "nextCursor": "again"},
])
def test_bad_discovery_never_publishes_partial_catalog(config, last):
    make, backend = config
    pages = [
        {"params": {}, "result": {"tools": [_tool("first")], "nextCursor": "again"}},
        {"params": {"cursor": "again"}, "result": last},
    ]
    router = _router(load_config(make({
        "bad": backend("omron", ["unexpected"], env={"FIXTURE_PAGES": json.dumps(pages)}),
        "ok": backend("delta", ["validate"]),
    })))
    try:
        bad, ok = router.backend_status()["backends"]
        assert bad["status"] == "error" and bad["tools_exposed"] == 0
        assert ok["status"] == "running" and ok["tools_exposed"] == 1
        assert router.call_tool({"name": "omron_first"})["isError"]
    finally:
        router.stop()


@pytest.mark.parametrize("reply", [
    {}, {"result": None}, {"result": {}}, {"result": {"content": "ok"}},
    {"error": {"message": "missing code"}}, {"result": {}, "error": {"code": -32602, "message": "both"}},
    {"jsonrpc": "1.0", "result": {"content": []}},
])
def test_invalid_response_cannot_be_mistaken_for_success(config, reply):
    make, backend = config
    router = _router(load_config(make({"cx": backend("omron", ["invalid", "read"], env={"FIXTURE_REPLY": json.dumps(reply)})})))
    try:
        result = router.call_tool({"name": "omron_invalid"})
        assert result["isError"] and "tools/call" in _payload(result)["error"]
        assert _payload(router.call_tool({"name": "omron_read"}))["called"] == "read"
    finally:
        router.stop()


def test_cancellation_targets_one_child_id_and_discards_its_late_reply(config):
    make, backend = config
    router = Router(load_config(make({"cx": backend("omron", ["hold", "barrier", "read"], timeout_s=3)})))

    def messages():
        yield json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize",
                          "params": {"protocolVersion": "2025-06-18"}})
        for key, label in [(1, "keep"), ("1", "cancel")]:
            yield json.dumps({"jsonrpc": "2.0", "id": key, "method": "tools/call",
                              "params": {"name": "omron_hold", "arguments": {"label": label}}})
        # The fixture replies only after both calls have reached the same backend.
        assert _payload(router.call_tool({"name": "omron_barrier"}))["in_flight"] == ["cancel", "keep"]
        for params in [None, {}, {"requestId": True}, {"requestId": []}, {"requestId": 42},
                       {"requestId": 1, "reason": 123}, {"requestId": "1", "reason": "stop this read"},
                       {"requestId": "1"}]:
            yield json.dumps({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": params})
        yield json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "omron_read"}})

    stdout = io.StringIO()
    StdioServer(router, messages(), stdout).serve()
    replies = list(map(json.loads, stdout.getvalue().splitlines()))
    assert len(replies) == 3
    by_id = {r["id"]: r["result"] for r in replies}
    assert set(by_id) == {0, 1, 2}
    assert _payload(by_id[1]) == {"survivor": "keep", "cancelled": "cancel", "reason": "stop this read"}
    assert _payload(by_id[2])["called"] == "read"


def test_unmatched_frames_and_timeout_do_not_break_later_calls(config):
    make, backend = config
    router = _router(load_config(make({"cx": backend("omron", ["silent", "noisy"], timeout_s=0.5)})))
    try:
        error = router.call_tool({"name": "omron_silent"})
        assert error["isError"] and "timed out" in _payload(error)["error"]
        assert _payload(router.call_tool({"name": "omron_noisy"}))["called"] == "noisy"
    finally:
        router.stop()


@pytest.mark.parametrize("init", [{"protocolVersion": "unknown"}, {"serverInfo": None}, {"capabilities": {}}])
def test_check_fails_on_incompatible_server(config, capsys, init):
    make, backend = config
    path = make({"cx": backend("omron", ["read"], env={"FIXTURE_INIT": json.dumps(init)})})
    assert main(["--config", str(path), "--check"]) == 1
    row, = json.loads(capsys.readouterr().out)["backends"]
    assert row["status"] == "error" and row["tools_exposed"] == 0


def test_check_requires_an_enabled_backend(config, capsys):
    make, _ = config
    assert main(["--config", str(make({"off": {"enabled": False}})), "--check"]) == 1
    assert json.loads(capsys.readouterr().out)["backends"] == []


@pytest.mark.parametrize("value", [0, -1, True, "NaN", "inf", None, "bad"])
def test_invalid_timeouts_are_config_errors(config, value):
    make, backend = config
    for field in ("timeout_s", "start_timeout_s"):
        with pytest.raises(ConfigError, match=field):
            load_config(make({"cx": backend("omron", ["read"], **{field: value})}))


def test_invalid_client_frames_do_not_end_session_or_dispatch_calls(config):
    make, backend = config
    router = Router(load_config(make({"cx": backend("omron", ["boom", "read"])})))
    requests = [
        None, [], {"jsonrpc": "2.0", "id": False, "method": "ping"},
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "unknown"}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "omron_boom", "arguments": []}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "omron_read"}},
    ]
    stdout = io.StringIO()
    StdioServer(router, io.StringIO("".join(json.dumps(m) + "\n" for m in requests)), stdout).serve()
    replies = list(map(json.loads, stdout.getvalue().splitlines()))
    assert [r["error"]["code"] for r in replies[:3]] == [-32600] * 3
    by_id = {r["id"]: r for r in replies[3:]}
    assert by_id[1]["result"]["protocolVersion"] == "2025-06-18"
    assert by_id[2]["error"]["code"] == -32602
    assert _payload(by_id[3]["result"])["called"] == "read"
