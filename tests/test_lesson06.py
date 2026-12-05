import io
import json
from datetime import datetime, timezone

import pytest
from conftest import ROOT, load
from fakes import FakeClient, response, text, tool_use

server = load("lessons/06/mcp_server.py")
client_mod = load("lessons/06/mcp_client.py")

META = "io.modelcontextprotocol/"


def meta(version="2026-07-28"):
    return {META + "protocolVersion": version, META + "clientCapabilities": {}}


def req(method, params=None, id_=1, version="2026-07-28"):
    params = dict(params or {})
    params["_meta"] = meta(version)
    return {"jsonrpc": "2.0", "id": id_, "method": method, "params": params}


# ---- the tools themselves -----------------------------------------------------

def test_normalize_arabic():
    out = server.normalize_arabic({"text": "إِنَّ  الأرقامَ ١٢٣ مُوحَّدةٌ عَلى"})
    assert out == "ان الارقام 123 موحدة علي"


@pytest.mark.parametrize("amount,expected", [("250", ("250.00", "37.50", "287.50")), ("٩٩٫٩٩", ("99.99", "15.00", "114.99")), (0, ("0.00", "0.00", "0.00"))])
def test_vat_total(amount, expected):
    data = json.loads(server.vat_total({"amount": amount}))
    assert (data["net"], data["vat"], data["total"]) == expected


@pytest.mark.parametrize("args", [{}, {"amount": "abc"}, {"amount": "-5"}, {"amount": True}, {"amount": "NaN"}, {"amount": [1]}])
def test_vat_total_rejects_bad_input(args):
    with pytest.raises(server.ToolInputError):
        server.vat_total(args)


def test_riyadh_time_is_utc_plus_3():
    fixed = lambda: datetime(2026, 11, 26, 21, 30, tzinfo=timezone.utc)
    assert server.riyadh_time({}, now=fixed) == "2026-11-27 00:30 (Asia/Riyadh)"
    with pytest.raises(server.ToolInputError):
        server.riyadh_time({"city": "جدة"})


def test_tool_definitions_follow_the_naming_rule_and_have_schemas():
    import re

    names = [t["name"] for t in server.TOOLS]
    assert names == list(server.HANDLERS)
    for tool in server.TOOLS:
        assert re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", tool["name"])
        assert tool["inputSchema"]["type"] == "object"
        assert tool["description"]


# ---- the protocol -------------------------------------------------------------

def test_discover_reports_versions_capabilities_and_identity():
    reply = server.handle(req("server/discover"))
    result = reply["result"]
    assert result["resultType"] == "complete"
    assert result["supportedVersions"] == ["2026-07-28"]
    assert "tools" in result["capabilities"]
    assert result["_meta"][META + "serverInfo"]["name"] == "arabic-desk"


def test_tools_list_is_deterministic():
    first = server.handle(req("tools/list"))["result"]["tools"]
    second = server.handle(req("tools/list", id_=2))["result"]["tools"]
    assert first == second and [t["name"] for t in first] == ["normalize_arabic", "vat_total", "riyadh_time"]


def test_every_request_is_checked_on_its_own():
    """Stateless: a good request earlier does not excuse a bad one later."""
    assert "result" in server.handle(req("tools/list"))
    bare = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
    assert server.handle(bare)["error"]["code"] == -32602
    no_caps = {"jsonrpc": "2.0", "id": 3, "method": "tools/list",
               "params": {"_meta": {META + "protocolVersion": "2026-07-28"}}}
    assert server.handle(no_caps)["error"]["code"] == -32602


def test_unsupported_version_lists_what_is_supported():
    error = server.handle(req("tools/list", version="1900-01-01"))["error"]
    assert error["code"] == -32022
    assert error["data"] == {"supported": ["2026-07-28"], "requested": "1900-01-01"}


def test_protocol_errors():
    assert server.handle(req("initialize"))["error"]["code"] == -32601
    assert server.handle(req("tools/call", {"name": "rm_rf", "arguments": {}}))["error"]["code"] == -32602
    assert server.handle(req("tools/call", {"name": "vat_total", "arguments": "250"}))["error"]["code"] == -32602
    assert server.handle({"id": 1, "method": "tools/list"})["error"]["code"] == -32600
    assert server.handle({"jsonrpc": "2.0", "id": None, "method": "tools/list"})["error"]["code"] == -32600


def test_tool_error_is_a_result_not_a_protocol_error():
    reply = server.handle(req("tools/call", {"name": "vat_total", "arguments": {"amount": "abc"}}))
    assert "error" not in reply
    assert reply["result"]["isError"] is True
    assert "ليس رقماً" in reply["result"]["content"][0]["text"]


def test_notifications_get_no_reply():
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {}}) is None


def test_serve_writes_one_line_per_reply_and_logs_to_stderr():
    lines = [json.dumps(req("tools/list", id_=1)), "", "not json", json.dumps(req("server/discover", id_=2))]
    out, err = io.StringIO(), io.StringIO()
    server.serve(io.StringIO("\n".join(lines) + "\n"), out, err)
    replies = [json.loads(line) for line in out.getvalue().splitlines()]
    assert [r.get("id") for r in replies] == [1, None, 2]
    assert replies[1]["error"]["code"] == -32700
    assert "ready" in err.getvalue() and "ready" not in out.getvalue()


# ---- the client, against the real subprocess ------------------------------------

def test_client_talks_to_the_real_server_over_stdio():
    with client_mod.StdioTransport() as transport:
        mcp = client_mod.MCPClient(transport)
        assert mcp.discover()["supportedVersions"] == ["2026-07-28"]
        assert [t["name"] for t in mcp.list_tools()] == ["normalize_arabic", "vat_total", "riyadh_time"]
        assert mcp.call_tool("vat_total", {"amount": "١٠٠"}) == ('{"net": "100.00", "vat": "15.00", "total": "115.00"}', False)
        text_, is_error = mcp.call_tool("vat_total", {"amount": "x"})
        assert is_error
    assert transport.process.returncode == 0  # it exited because stdin closed


def test_client_raises_protocol_errors():
    mcp = client_mod.MCPClient(client_mod.InProcessTransport(server.handle), version="1900-01-01")
    with pytest.raises(client_mod.MCPError) as error:
        mcp.list_tools()
    assert error.value.code == -32022 and error.value.data["supported"] == ["2026-07-28"]


def test_client_rejects_a_reply_with_the_wrong_id():
    mcp = client_mod.MCPClient(client_mod.InProcessTransport(lambda m: {**server.handle(m), "id": 99}))
    with pytest.raises(client_mod.MCPError):
        mcp.discover()


def test_mcp_tools_become_claude_tools():
    tools = client_mod.to_claude_tools(server.TOOLS)
    assert tools[1] == {
        "name": "vat_total",
        "description": server.TOOLS[1]["description"],
        "input_schema": server.TOOLS[1]["inputSchema"],
    }


# ---- the agent ------------------------------------------------------------------

def in_process():
    return client_mod.MCPClient(client_mod.InProcessTransport(server.handle))


def test_agent_forwards_tool_calls_to_the_server():
    fake = FakeClient([
        response(tool_use("vat_total", {"amount": "٢٥٠"}, "t1"), stop_reason="tool_use"),
        response(text("الإجمالي 287.50 ريالاً.")),
    ])
    result = client_mod.run_agent(fake, in_process(), "كم الإجمالي؟", client_mod.allow_list("vat_total"))
    assert result.stop == "done" and result.steps == 2
    sent = fake.requests[0]["tools"]
    assert [t["name"] for t in sent] == ["normalize_arabic", "vat_total", "riyadh_time"]
    tool_result = fake.requests[1]["messages"][-1]["content"][0]
    assert tool_result["tool_use_id"] == "t1" and tool_result["is_error"] is False
    assert "287.50" in tool_result["content"]


def test_agent_sends_tool_errors_back_so_the_model_can_retry():
    fake = FakeClient([
        response(tool_use("vat_total", {"amount": "مئتان"}, "t1"), stop_reason="tool_use"),
        response(tool_use("vat_total", {"amount": "200"}, "t2"), stop_reason="tool_use"),
        response(text("الإجمالي 230.00 ريالاً.")),
    ])
    result = client_mod.run_agent(fake, in_process(), "؟", client_mod.allow_list("vat_total"))
    assert [c[3] for c in result.calls] == [True, False]
    assert fake.requests[1]["messages"][-1]["content"][0]["is_error"] is True


def test_agent_never_calls_a_tool_you_did_not_approve():
    called = []
    mcp = client_mod.MCPClient(client_mod.InProcessTransport(lambda m: called.append(m["method"]) or server.handle(m)))
    fake = FakeClient([
        response(tool_use("riyadh_time", {}, "t1"), stop_reason="tool_use"),
        response(text("لا أستطيع معرفة الوقت.")),
    ])
    result = client_mod.run_agent(fake, mcp, "كم الساعة؟", client_mod.allow_list("vat_total"))
    assert "tools/call" not in called
    assert result.calls[0][4] is False
    assert fake.requests[1]["messages"][-1]["content"][0]["is_error"] is True


@pytest.mark.parametrize("answer", ["yes", 1, None, "نعم"])
def test_only_true_counts_as_approval(answer):
    fake = FakeClient([response(tool_use("vat_total", {"amount": "1"}, "t1"), stop_reason="tool_use"), response(text("."))])
    result = client_mod.run_agent(fake, in_process(), "؟", lambda n, a: answer)
    assert result.calls[0][4] is False


def test_agent_stops_at_max_steps():
    fake = FakeClient([response(tool_use("riyadh_time", {}), stop_reason="tool_use") for _ in range(3)])
    result = client_mod.run_agent(fake, in_process(), "؟", client_mod.allow_list("riyadh_time"), max_steps=3)
    assert result.stop == "max_steps"


def test_server_imports_nothing_that_reaches_the_network_or_a_shell():
    import ast

    tree = ast.parse((ROOT / "lessons/06/mcp_server.py").read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in ("eval", "exec"), node.func.id
    assert not imported & {"subprocess", "socket", "urllib", "http", "requests", "os", "shutil"}
