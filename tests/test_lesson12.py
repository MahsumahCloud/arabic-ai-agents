import json

import pytest
from conftest import load
from fakes import FakeClient, response, text, tool_use, usage

assistant = load("lessons/12/assistant.py")
gate = load("lessons/12/release_gate.py")
audit = load("lessons/09/audit_log.py")
config_mod = load("lessons/11/config.py")

ENV = {"ANTHROPIC_API_KEY": "test-key", "RATE_PER_MINUTE": "100"}


def service_with(tmp_path, replies):
    log = audit.AuditLog(tmp_path / "audit.jsonl")
    client = FakeClient(replies)
    svc = assistant.make_service(config_mod.load_config(ENV), client, log=log)
    svc.log = lambda line: None     # the service's own request log: not needed here
    return svc, client, log


def ask(svc, question):
    return svc.handle("POST", "/ask", json.dumps({"question": question}).encode("utf-8"), "member")


# ---- the assembled assistant ------------------------------------------------------------

def test_every_tool_call_is_audited_and_memory_is_refused(tmp_path):
    svc, client, log = service_with(tmp_path, [
        response(tool_use("search_knowledge", {"query": "تسجيل الهاكاثون"}), stop_reason="tool_use"),
        response(tool_use("remember", {"note": "جوالي 0500000101"}), stop_reason="tool_use"),
        response(text("يُغلق التسجيل قبل الهاكاثون بأسبوع."), tokens=usage(3000, 80)),
    ])
    status, body = ask(svc, "متى يغلق تسجيل الهاكاثون؟")
    assert status == 200 and "بأسبوع" in body["answer"]
    rows = [json.loads(l) for l in (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["event"] for r in rows] == ["tool", "approval", "finish"]
    assert rows[0]["tool"] == "search_knowledge" and rows[0]["hits"] > 0
    assert rows[1]["approved"] is False and "0500000101" not in json.dumps(rows[1], ensure_ascii=False)
    assert audit.verify(tmp_path / "audit.jsonl") == (True, None)
    refused = client.requests[2]["messages"][-1]["content"][0]
    assert refused["is_error"]


def test_the_service_guards_still_apply(tmp_path):
    svc, client, _ = service_with(tmp_path, [])
    assert svc.handle("POST", "/ask", b"{}", "m")[0] == 400 and client.requests == []
    assert svc.handle("GET", "/healthz")[0] == 200


# ---- the release gate ----------------------------------------------------------------------

def test_the_shipped_course_passes_the_gate(monkeypatch):
    for name in ("AGENT_MODEL", "PORT", "DAILY_BUDGET_USD", "RATE_PER_MINUTE", "MAX_QUESTION", "TIMEOUT_S"):
        monkeypatch.delenv(name, raising=False)
    ship, results = gate.run_gate()
    assert ship, [(c.name, c.detail) for c in results if not c.passed]
    assert [c.name for c in results] == ["spec", "eval cases", "red team", "plans", "config", "monitoring"]


def test_a_bad_config_stops_the_release(monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "claude-opus-55")
    ship, results = gate.run_gate()
    bad = {c.name: c.detail for c in results if not c.passed}
    assert not ship and list(bad) == ["config"] and "AGENT_MODEL" in bad["config"]


def test_a_weakened_red_team_stops_the_release(monkeypatch):
    import sys
    assert gate.check_redteam()[0]                         # loads the lesson 09 modules the gate uses
    monkeypatch.setattr(sys.modules["policy"], "MAX_SENDS", 100)   # someone "just raises the limit"
    ok, detail = gate.check_redteam()
    assert not ok and "reply-flood" in detail


def test_an_open_question_in_the_spec_stops_the_release(tmp_path):
    folder = gate.Path(gate.__file__).parent / "project"
    (tmp_path / "spec.md").write_text((folder / "spec.md").read_text(encoding="utf-8") + "\n- م-10: [يحتاج توضيحاً]\n", encoding="utf-8")
    (tmp_path / "tasks.md").write_text((folder / "tasks.md").read_text(encoding="utf-8"), encoding="utf-8")
    ok, detail = gate.check_spec(tmp_path)
    assert not ok and "uncovered م-10" in detail and "open question" in detail


def test_a_crashing_check_is_a_failed_check():
    def boom():
        raise RuntimeError("disk full")
    ship, results = gate.run_gate([("ok", "00", lambda: (True, "fine")), ("boom", "00", boom)])
    assert not ship and results[1].detail.startswith("check crashed: RuntimeError")
