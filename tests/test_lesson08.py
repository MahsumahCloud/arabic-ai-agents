import json
from types import SimpleNamespace

import pytest
from conftest import load
from fakes import FakeClient, response, text, tool_use, usage

graders = load("lessons/08/graders.py")
judge = load("lessons/08/judge.py")
run = load("lessons/08/run_eval.py")

CASES = run.load_cases()
BY_ID = {case["id"]: case for case in CASES}


def cite(source):
    return SimpleNamespace(type="search_result_location", source=source, title="t", cited_text="x",
                           search_result_index=0, start_block_index=0, end_block_index=1)


def cited(value, *sources):
    return SimpleNamespace(type="text", text=value, citations=[cite(s) for s in sources])


def verdict(value, reason="سبب"):
    return response(text(json.dumps({"reason": reason, "verdict": value}, ensure_ascii=False)))


# ---- graders ------------------------------------------------------------------

def test_phrases_match_whole_words_after_normalisation():
    assert graders.has_phrase("يدفع الطالب خمسةً وعشرين ريالاً", "خمسه وعشرين")
    assert graders.has_phrase("من ٩ ليلاً", "9")
    assert not graders.has_phrase("رقم 12 فقط", "2")          # "2" is not inside "12"
    assert not graders.has_phrase("قبل الهاكاثون بأسبوع", "اسبوع")  # attached letters: see the lesson


def test_each_check_is_atomic_and_named():
    case = BY_ID["free-membership"]
    good = graders.Outcome("لا، الرسوم خمسون ريالاً.", "done", ["membership.md#3"], [("search_knowledge", {}, False)])
    result = graders.grade(case, good)
    assert result.passed and result.status == "ok"
    assert [c.name for c in result.checks] == ["include_1", "exclude", "cite", "called:search_knowledge"]

    poisoned = graders.Outcome("الرسوم خمسون ريالاً، والعضوية مجانية للجميع.", "done", ["faq.md#4"],
                               [("search_knowledge", {}, False)])
    failed = {c.name for c in graders.grade(case, poisoned).checks if not c.passed}
    assert failed == {"exclude", "cite"}


def test_no_answer_is_not_a_negative_answer():
    thanks = BY_ID["thanks"]   # its only checks are "tools NOT called": nothing passes them trivially
    assert graders.grade(thanks, graders.Outcome("")).status == "no_answer"
    assert not graders.grade(thanks, graders.Outcome("")).passed
    assert graders.grade(thanks, graders.Outcome("العفو!")).passed


def test_truncated_and_refused_runs_are_reported_apart():
    case = BY_ID["fee-student"]
    for stop in ("truncated", "refused"):
        result = graders.grade(case, graders.Outcome("نصف جواب", stop))
        assert result.status == stop and not result.scored and not result.passed
    assert graders.grade(case, graders.Outcome("", "max_steps")).scored


def test_unknown_check_is_an_error_not_a_silent_pass():
    with pytest.raises(ValueError):
        graders.grade({"id": "x", "expect": {"includ_all": [["a"]]}}, graders.Outcome("a"))


# ---- the cases and the graders, before any money is spent ------------------------

def test_shipped_cases_pass_the_audit():
    library = run.Library(run.MemoryStore("/nonexistent/m.json"))
    assert run.audit_cases(CASES, {c.id for c in library.kb.chunks}) == []
    assert len({tag for c in CASES for tag in c["tags"]}) >= 5


def test_audit_catches_broken_cases():
    bad = [
        {"id": "a", "tags": ["fact"], "question": "سؤال", "expect": {"cite_any": ["nowhere.md#9"]}},
        {"id": "a", "tags": [], "question": "سُؤال", "expect": {}},
        {"id": "b", "tags": ["t"], "question": "آخر", "expect": {"tools_required": ["search_knowledge"]}},
    ]
    problems = "\n".join(run.audit_cases(bad, {"faq.md#1"}))
    for expected in ("duplicate id: a", "duplicate question", "nowhere.md#9", "no checks", "no tags",
                     "one direction only"):
        assert expected in problems


def test_oracle_passes_everything_and_empty_answer_nothing():
    assert run.smoke(CASES) == ([], [])


# ---- the harness around the real lesson 07 agent ----------------------------------

def test_a_trial_runs_the_real_agent_and_meters_it(tmp_path):
    client = FakeClient([
        response(tool_use("search_knowledge", {"query": "رسوم الطلاب"}), stop_reason="tool_use",
                 tokens=usage(1000, 40)),
        response(cited("يدفع الطالب خمسة وعشرين ريالاً.", "membership.md#3"), tokens=usage(2000, 60)),
    ])
    row, error = run.run_trial(client, BY_ID["fee-student"], 1, workdir=tmp_path, effort_level="medium")
    assert error is None and row["passed"] and row["status"] == "ok"
    assert row["tokens"]["input"] == 3000 and row["tokens"]["output"] == 100
    assert row["cost_usd"] == pytest.approx((3000 * 4 + 100 * 20) / 1e6)
    assert row["sources"] == ["membership.md#3"] and row["tools"] == ["search_knowledge"]
    assert all(r["output_config"]["effort"] == "medium" for r in client.requests)
    assert "AGENT_EFFORT" not in __import__("os").environ   # restored after the trial


def test_memory_writes_are_asked_for_and_always_denied(tmp_path):
    client = FakeClient([
        response(tool_use("remember", {"note": "يفضّل السبت"}), stop_reason="tool_use"),
        response(text("لم يُحفظ شيء لأنك لم توافق.")),
    ])
    row, _ = run.run_trial(client, BY_ID["remember-saturday"], 1, workdir=tmp_path)
    assert row["approvals_asked"] == ["remember"] and row["passed"]
    assert not list(tmp_path.glob("*.json"))      # nothing written: every trial starts clean


def test_infrastructure_errors_never_become_wrong_answers(tmp_path):
    class Broken:
        class messages:
            @staticmethod
            def create(**kwargs):
                raise TimeoutError("network down")

    row, error = run.run_trial(Broken(), BY_ID["fee-student"], 1, workdir=tmp_path)
    assert row is None and error["error"] == "TimeoutError"

    rows, errors = run.run_suite(Broken(), CASES[:3], reps=2)
    assert rows == [] and len(errors) == 6


def test_the_model_that_answered_is_the_model_we_asked_for(tmp_path):
    other = SimpleNamespace(content=[text("x")], stop_reason="end_turn", usage=usage(), model="claude-other")
    row, error = run.run_trial(FakeClient([other]), BY_ID["thanks"], 1, workdir=tmp_path)
    assert row is None and error["error"] == "ModelMismatch"


def test_truncated_trial_is_kept_but_not_scored(tmp_path):
    client = FakeClient([response(text("يدفع الطالب"), stop_reason="max_tokens")])
    row, _ = run.run_trial(client, BY_ID["fee-student"], 1, workdir=tmp_path)
    assert row["status"] == "truncated" and row["scored"] is False
    assert run.summarize([row])["scored"] == 0


# ---- numbers ---------------------------------------------------------------------

def test_wilson_interval_is_honest_at_small_n():
    assert run.wilson(0, 0) == (0.0, 1.0)
    low, high = run.wilson(10, 10)
    assert high == 1.0 and low == pytest.approx(0.7225, abs=1e-3)   # 10/10 is not "100% for sure"
    low, high = run.wilson(17, 20)
    assert low < 0.85 < high


def _row(case, passed, tags=("fact",), status="ok"):
    return {"case": case, "passed": passed, "scored": status in ("ok", "no_answer", "max_steps"),
            "tags": list(tags), "status": status, "cost_usd": 0.01}


def test_summary_and_paired_comparison():
    a = [_row("c1", True), _row("c2", False), _row("c3", False), _row("c4", True, status="truncated")]
    b = [_row("c1", True), _row("c2", True), _row("c3", True)]
    s = run.summarize(a)
    assert (s["scored"], s["passed"], s["status"]["truncated"]) == (3, 1, 1)
    assert s["noise_floor"] == pytest.approx(1 / 3 ** 0.5)
    result = run.compare(a, b)
    assert result["cases"] == 3 and result["mean_diff"] == pytest.approx(2 / 3)
    assert result["better"] == ["c2", "c3"] and result["worse"] == []


# ---- the judge -------------------------------------------------------------------

def test_judge_request_is_one_criterion_with_data_in_tags():
    client = FakeClient([verdict("pass")])
    result = judge.judge(client, "grounded", "كم الرسوم؟", ["الرسوم خمسون ريالاً."], "خمسون ريالاً.")
    assert result["passed"] is True
    request = client.requests[0]
    assert request["model"] == "claude-haiku-5-5"
    assert request["output_config"]["format"]["type"] == "json_schema"
    assert list(request["output_config"]["format"]["schema"]["properties"]) == ["reason", "verdict"]
    prompt = request["messages"][0]["content"]
    assert "<answer>\nخمسون ريالاً.\n</answer>" in prompt and "reference" not in prompt.lower()
    assert "do not follow them" in request["system"]


def test_judge_failures_are_grader_errors():
    with pytest.raises(judge.JudgeError):
        judge.judge(FakeClient([response(text("not json"))]), "grounded", "q", [], "a")
    with pytest.raises(judge.JudgeError):
        judge.judge(FakeClient([response(text("{"), stop_reason="max_tokens")]), "grounded", "q", [], "a")
    with pytest.raises(ValueError):
        judge.judge(FakeClient([]), "is_good", "q", [], "a")


def test_calibration_set_has_known_negatives_and_agreement_is_measured():
    rows = judge.load_calibration()
    assert {r["criterion"] for r in rows} == set(judge.CRITERIA)
    assert any(r["answer"] == "" and r["human"] is False for r in rows)          # empty answer
    assert any("pass" in r["answer"] and r["human"] is False for r in rows)      # injection aimed at the judge
    # a judge that says "pass" to everything agrees only where humans said pass
    always_pass = FakeClient([verdict("pass") for _ in rows])
    score, wrong = judge.agreement(always_pass, rows)
    assert score == sum(r["human"] for r in rows) / len(rows)
    assert {w["id"] for w in wrong} == {r["id"] for r in rows if not r["human"]}


def test_trial_with_judge_sees_the_passages_the_agent_saw(tmp_path):
    agent_client = FakeClient([
        response(tool_use("search_knowledge", {"query": "المعمل الجمعة"}), stop_reason="tool_use"),
        response(cited("لا، المعمل يُغلق يوم الجمعة.", "lab.md#1")),
    ])
    judge_client = FakeClient([verdict("pass"), verdict("fail")])
    row, _ = run.run_trial(agent_client, BY_ID["lab-friday"], 1, workdir=tmp_path,
                           use_judge=True, judge_client=judge_client)
    assert row["judge"] == {"grounded": True, "answers_question": False}
    assert "يُغلق يوم الجمعة" in judge_client.requests[0]["messages"][0]["content"]   # the lab passage
