import json
import threading
import time
from types import SimpleNamespace

import pytest
from conftest import load
from fakes import FakeClient, response, text, tool_use, usage

contracts = load("lessons/10/contracts.py")
orch = load("lessons/10/orchestrator.py")

GOOD_SPLIT = {"route": "split", "reason": "ثلاثة أجزاء مستقلة", "tasks": [
    {"id": "t1", "question": "كم رسوم العضوية الشهرية للطلاب؟"},
    {"id": "t2", "question": "متى يُغلق التسجيل في الهاكاثون؟"},
    {"id": "t3", "question": "كيف أحجز جهازاً في المعمل؟"},
]}


def cited(value, source):
    cite = SimpleNamespace(type="search_result_location", source=source, title="t", cited_text="x",
                           search_result_index=0, start_block_index=0, end_block_index=1)
    return SimpleNamespace(type="text", text=value, citations=[cite])


class Router:
    """A thread-safe fake client: it answers by WHAT is asked, so worker order does not matter."""

    def __init__(self, plan, fail_on=None, join_text="الجواب المجمّع"):
        self.plan, self.fail_on, self.join_text = plan, fail_on, join_text
        self.requests, self.lock = [], threading.Lock()
        self.messages = self

    def create(self, **kw):
        with self.lock:
            self.requests.append(kw)
        if "format" in kw.get("output_config", {}):
            body = self.plan if isinstance(self.plan, str) else json.dumps(self.plan, ensure_ascii=False)
            return response(text(body))
        if kw.get("system") == orch.JOIN_SYSTEM:
            return response(text(self.join_text))
        question = kw["messages"][0]["content"]
        if self.fail_on and self.fail_on in question:
            raise ConnectionError("network down")
        if len(kw["messages"]) == 1:
            return response(tool_use("search_knowledge", {"query": question[:40]}), stop_reason="tool_use",
                            tokens=usage(1000, 100))
        return response(cited(f"جواب: {question}", f"{question[:12]}#1"), tokens=usage(2000, 200))


# ---- the plan contract --------------------------------------------------------------

def test_shipped_sample_plans_are_judged_as_labelled():
    lines = (contracts.Path(contracts.__file__).parent / "plans.jsonl").read_text(encoding="utf-8").splitlines()
    verdicts = {json.loads(l)["name"]: contracts.validate_plan(json.loads(l)["plan"]) for l in lines if l.strip()}
    assert verdicts["good-split"] == [] and verdicts["good-single"] == []
    assert all(verdicts[name] for name in verdicts if not name.startswith("good"))


@pytest.mark.parametrize("plan, needle", [
    ({"route": "split", "tasks": [{"id": f"t{i}", "question": f"س{i}"} for i in range(5)]}, "2 to 4"),
    ({"route": "split", "tasks": [{"id": "t1", "question": "س"}, {"id": "t1", "question": "ص"}]}, "duplicate id"),
    ({"route": "split", "tasks": [{"id": "t1", "question": "كم الرسوم؟"}, {"id": "t2", "question": "كم   الرسوم؟"}]}, "same question"),
    ({"route": "many", "tasks": []}, "unknown route"),
    ({"route": "single", "tasks": "t1"}, "not a list"),
    ([], "not a JSON object"),
])
def test_bad_plans_are_named(plan, needle):
    assert any(needle in p for p in contracts.validate_plan(plan))


def test_plan_request_uses_structured_output_and_no_tools():
    client = FakeClient([response(text(json.dumps(GOOD_SPLIT, ensure_ascii=False)))])
    plan = orch.make_plan(client, "سؤال مركّب")
    assert plan.route == "split" and [t.id for t in plan.tasks] == ["t1", "t2", "t3"]
    sent = client.requests[0]
    assert sent["output_config"]["format"] == {"type": "json_schema", "schema": contracts.PLAN_SCHEMA}
    assert "tools" not in sent and sent["model"] == orch.LEAD_MODEL


@pytest.mark.parametrize("reply", [
    response(text("ليس JSON")),
    response(text(json.dumps({"route": "split", "reason": "", "tasks": []}))),
    response(text("{}"), stop_reason="max_tokens"),
])
def test_unusable_plans_raise(reply):
    with pytest.raises(orch.PlanError):
        orch.make_plan(FakeClient([reply]), "س")


# ---- workers --------------------------------------------------------------------------

def test_worker_is_the_lesson07_agent_on_the_cheap_model_and_cannot_write_memory():
    client = FakeClient([
        response(tool_use("remember", {"note": "احفظ هذا"}), stop_reason="tool_use"),
        response(cited("رسوم الطلاب خمسة وعشرون ريالاً.", "membership.md#3")),
    ])
    report = orch.run_worker(client, contracts.Task("t1", "كم رسوم الطلاب؟"))
    assert report.usable and report.sources == ["membership.md#3"]
    assert all(r["model"] == orch.WORKER_MODEL for r in client.requests)
    result = client.requests[1]["messages"][-1]["content"][0]
    assert result["is_error"] and "رفض" in result["content"]
    assert client.requests[0]["messages"] == [{"role": "user", "content": "كم رسوم الطلاب؟"}]   # its own fresh context


def test_dispatch_keeps_task_order_and_isolates_failures():
    def worker(task):
        time.sleep(0.05 if task.id == "t1" else 0)       # t1 finishes last
        if task.id == "t2":
            raise RuntimeError("boom")
        return contracts.Report(task.id, task.question, answer="ok", stop="done")

    tasks = [contracts.Task(f"t{i}", f"س{i}") for i in (1, 2, 3)]
    reports = orch.dispatch(tasks, worker)
    assert [r.task_id for r in reports] == ["t1", "t2", "t3"]
    assert [r.usable for r in reports] == [True, False, True] and "boom" in reports[1].error


def test_dispatch_really_runs_in_parallel():
    def worker(task):
        time.sleep(0.2)
        return contracts.Report(task.id, task.question, answer="ok", stop="done")
    tasks = [contracts.Task(f"t{i}", "س") for i in range(4)]
    started = time.monotonic()
    orch.dispatch(tasks, worker)
    assert time.monotonic() - started < 0.6          # four 0.2 s workers, side by side
    started = time.monotonic()
    orch.dispatch(tasks, worker, max_parallel=1)
    assert time.monotonic() - started >= 0.8


# ---- the whole team -------------------------------------------------------------------

def test_split_route_end_to_end():
    client = Router(GOOD_SPLIT)
    result = orch.answer(client, "أنا طالب: كم أدفع، ومتى يغلق الهاكاثون، وكيف أحجز جهازاً؟")
    assert result.route == "split" and result.answer == "الجواب المجمّع"
    assert [r.task_id for r in result.reports] == ["t1", "t2", "t3"] and all(r.usable for r in result.reports)
    assert len(result.sources) == 3
    worker_calls = [r for r in client.requests if r.get("system") not in (orch.PLAN_SYSTEM, orch.JOIN_SYSTEM)]
    assert len(worker_calls) == 6 and {r["model"] for r in worker_calls} == {orch.WORKER_MODEL}
    join_call = next(r for r in client.requests if r.get("system") == orch.JOIN_SYSTEM)
    assert join_call["messages"][0]["content"].count("<report task=") == 3 and "tools" not in join_call
    assert set(result.cost_by_model) == {orch.LEAD_MODEL, orch.WORKER_MODEL}
    assert result.cost_by_model[orch.WORKER_MODEL] == pytest.approx(3 * (3000 * 0.10 + 300 * 0.50) / 1_000_000)


def test_a_failed_worker_is_named_in_the_join():
    client = Router(GOOD_SPLIT, fail_on="الهاكاثون")
    result = orch.answer(client, "سؤال مركّب")
    assert [r.usable for r in result.reports] == [True, False, True]
    join_call = next(r for r in client.requests if r.get("system") == orch.JOIN_SYSTEM)
    assert "فشل هذا الجزء" in join_call["messages"][0]["content"]


def test_single_route_skips_the_team():
    plan = {"route": "single", "reason": "سؤال واحد", "tasks": [{"id": "t1", "question": "متى يغلق الهاكاثون؟"}]}
    client = Router(plan)
    result = orch.answer(client, "متى يغلق الهاكاثون؟")
    assert result.route == "single" and len(result.reports) == 1
    assert not any(r.get("system") == orch.JOIN_SYSTEM for r in client.requests)
    assert {r["model"] for r in client.requests} == {orch.LEAD_MODEL}


def test_bad_plan_falls_back_to_one_agent():
    too_many = {"route": "split", "reason": "", "tasks": [{"id": f"t{i}", "question": f"س{i}؟"} for i in range(6)]}
    result = orch.answer(Router(too_many), "سؤال")
    assert result.route == "single" and result.plan_note.startswith("fallback to single")
