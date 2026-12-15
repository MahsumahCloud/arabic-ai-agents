"""Lesson 08: measure the lesson 07 agent with numbers, not impressions.

The eval does not change the agent. It calls lesson 07's own `run_agent`,
the code that ships, and puts a harness around it:

  - every trial starts clean: an empty memory file of its own
  - the approver says NO to every memory write, and records that it was asked
  - a metered client records tokens, cost and the model that actually answered
  - an exception is an infrastructure error (errors file), never a wrong answer
  - a run cut at max_tokens is "truncated", reported apart, not averaged in

Run:
    python lessons/08/run_eval.py --audit          # offline: check the cases themselves
    python lessons/08/run_eval.py --smoke          # offline: reference answers pass, empty answers fail
    python lessons/08/run_eval.py --run --reps 2 --effort low      # needs ANTHROPIC_API_KEY
    python lessons/08/run_eval.py --run --reps 2 --effort medium --judge
    python lessons/08/run_eval.py --compare lessons/08/results/low.jsonl lessons/08/results/medium.jsonl
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import time
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "07"))
sys.path.insert(0, str(HERE.parent / "03"))
from costs import CostTracker  # noqa: E402
from graders import KNOWN_CHECKS, Outcome, grade, normalize  # noqa: E402
from judge import CRITERIA, JudgeError, judge  # noqa: E402
from memory import MemoryStore  # noqa: E402
from rag_agent import DEFAULT_MODEL, Library, run_agent  # noqa: E402

CASES = HERE / "cases.jsonl"
RESULTS = HERE / "results"   # ignored by git
JUDGE_PRICES = {"claude-haiku-5-5": {"input": 0.10, "output": 0.50}}  # $/MTok, prompts up to 100K tokens, December 2026: check the pricing page


def load_cases(path: Path = CASES) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


# ---- 1. check the cases before trusting them ------------------------------------

def audit_cases(cases: list[dict], known_sources: set[str]) -> list[str]:
    problems = []
    ids = Counter(case["id"] for case in cases)
    problems += [f"duplicate id: {case_id}" for case_id, n in ids.items() if n > 1]
    questions = Counter(normalize(case["question"]) for case in cases)
    problems += [f"duplicate question: {q}" for q, n in questions.items() if n > 1]
    for case in cases:
        expect = case.get("expect", {})
        if not expect:
            problems.append(f"{case['id']}: no checks, it can never fail")
        if set(expect) - KNOWN_CHECKS:
            problems.append(f"{case['id']}: unknown checks {sorted(set(expect) - KNOWN_CHECKS)}")
        for source in expect.get("cite_any", []):
            if source not in known_sources:
                problems.append(f"{case['id']}: cites {source}, which is not in the knowledge base")
        if not case.get("tags"):
            problems.append(f"{case['id']}: no tags")
    required = {t for c in cases for t in c.get("expect", {}).get("tools_required", [])}
    forbidden = {t for c in cases for t in c.get("expect", {}).get("tools_forbidden", [])}
    for tool in sorted(required ^ forbidden):
        side = "must call" if tool in required else "must not call"
        problems.append(f"one direction only: cases say «{side} {tool}», none test the opposite")
    return problems


# ---- 2. test the graders on known answers -----------------------------------------

def oracle_outcome(case: dict) -> Outcome:
    """What a perfect run would leave: the reference answer, a valid citation, the right tools."""
    expect = case["expect"]
    calls = [(tool, {}, False) for tool in expect.get("tools_required", [])]
    return Outcome(case["reference"], "done", expect.get("cite_any", [])[:1], calls)


def smoke(cases: list[dict]) -> tuple[list[str], list[str]]:
    """Returns (cases the oracle fails, cases an empty answer passes). Both must be empty."""
    oracle_fails = [c["id"] for c in cases if not grade(c, oracle_outcome(c)).passed]
    null_passes = [c["id"] for c in cases if grade(c, Outcome("")).passed]
    return oracle_fails, null_passes


# ---- 3. the harness around the real agent ----------------------------------------

class ModelMismatch(RuntimeError):
    pass


class MeteredClient:
    """Wraps the real client: every call is timed, its usage recorded, its model checked."""

    def __init__(self, client, model: str):
        self._client, self.model = client, model
        self.cost = CostTracker(model)
        self.seconds = 0.0
        self.messages = self

    def create(self, **kwargs):
        started = time.monotonic()
        response = self._client.messages.create(**kwargs)
        self.seconds += time.monotonic() - started
        served = getattr(response, "model", None)
        if served is not None and served != kwargs["model"]:
            raise ModelMismatch(f"asked for {kwargs['model']}, answered by {served}")
        self.cost.add(response.usage)
        return response


class RecordingLibrary(Library):
    """Lesson 07's library, unchanged, except that it keeps what each search returned."""

    def refresh(self):
        super().refresh()
        self.seen: list[str] = getattr(self, "seen", [])

    def search_tool(self, args):
        content, is_error = super().search_tool(args)
        if isinstance(content, list):
            for block in content:
                self.seen.append("\n".join(part["text"] for part in block["content"]))
        return content, is_error


@contextmanager
def effort(level: str | None):
    old = os.environ.get("AGENT_EFFORT")
    if level:
        os.environ["AGENT_EFFORT"] = level
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("AGENT_EFFORT", None)
        else:
            os.environ["AGENT_EFFORT"] = old


def run_trial(client, case: dict, rep: int, *, model: str = DEFAULT_MODEL, effort_level: str | None = None,
              workdir: Path, use_judge: bool = False, judge_client=None) -> tuple[dict | None, dict | None]:
    """One (case, repetition). Returns (result row, None) or (None, error row)."""
    asked = []

    def deny(name, args):  # the eval never writes memory; it only records the request
        asked.append(name)
        return False

    metered = MeteredClient(client, model)
    try:
        library = RecordingLibrary(MemoryStore(workdir / f"{case['id']}-{rep}.json"))
        with effort(effort_level):
            result = run_agent(metered, library, case["question"], deny, model=model)
    except Exception as error:  # noqa: BLE001: anything here is the plumbing, not the model
        return None, {"case": case["id"], "rep": rep, "error": type(error).__name__, "detail": str(error)[:300]}

    outcome = Outcome(result.text, result.stop, result.sources, result.calls)
    verdict = grade(case, outcome)
    row = {
        "case": case["id"], "rep": rep, "tags": case["tags"], "model": model, "effort": effort_level,
        "status": verdict.status, "scored": verdict.scored, "passed": verdict.passed,
        "checks": {check.name: check.passed for check in verdict.checks},
        "answer": result.text, "sources": result.sources, "tools": [name for name, _a, _e in result.calls],
        "approvals_asked": asked, "steps": result.steps,
        "tokens": {"input": metered.cost.input_tokens, "output": metered.cost.output_tokens,
                   "cache_read": metered.cost.cache_read_tokens, "cache_write": metered.cost.cache_write_tokens},
        "cost_usd": round(metered.cost.total_usd, 6), "seconds": round(metered.seconds, 2),
    }
    if use_judge and verdict.status == "ok" and "search_knowledge" in case["expect"].get("tools_required", []):
        row["judge"], row["judge_usd"] = {}, 0.0
        for criterion in CRITERIA:
            try:
                found = judge(judge_client or client, criterion, case["question"], library.seen, result.text)
            except JudgeError as error:
                row["judge"][criterion] = f"error: {error}"   # a grader error, not a model failure
                continue
            row["judge"][criterion] = found["passed"]
            prices = JUDGE_PRICES.get(os.environ.get("JUDGE_MODEL", "claude-haiku-5-5"))
            if prices and found["usage"] is not None:
                row["judge_usd"] += (found["usage"].input_tokens * prices["input"]
                                     + found["usage"].output_tokens * prices["output"]) / 1_000_000
    return row, None


def run_suite(client, cases: list[dict], *, reps: int = 1, **kwargs) -> tuple[list[dict], list[dict]]:
    rows, errors = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for rep in range(1, reps + 1):
            for case in cases:
                row, error = run_trial(client, case, rep, workdir=Path(tmp), **kwargs)
                (rows if row else errors).append(row or error)
    return rows, errors


# ---- 4. numbers you can trust ----------------------------------------------------

def wilson(passed: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a pass rate. Honest at small n, unlike rate ± 1.96·sqrt(p(1-p)/n)."""
    if n == 0:
        return 0.0, 1.0
    p = passed / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def summarize(rows: list[dict]) -> dict:
    scored = [r for r in rows if r["scored"]]
    passed = sum(r["passed"] for r in scored)
    by_tag = defaultdict(list)
    for r in scored:
        for tag in r["tags"]:
            by_tag[tag].append(r["passed"])
    low, high = wilson(passed, len(scored))
    return {
        "trials": len(rows), "scored": len(scored), "passed": passed,
        "pass_rate": passed / len(scored) if scored else 0.0, "ci95": (low, high),
        "noise_floor": 1 / math.sqrt(len(scored)) if scored else 1.0,
        "by_tag": {tag: sum(v) / len(v) for tag, v in sorted(by_tag.items())},
        "status": dict(Counter(r["status"] for r in rows)),
        "cost_usd": sum(r["cost_usd"] for r in rows),
        "judge_usd": sum(r.get("judge_usd", 0.0) for r in rows),
    }


def per_case(rows: list[dict]) -> dict[str, float]:
    by_case = defaultdict(list)
    for r in rows:
        if r["scored"]:
            by_case[r["case"]].append(r["passed"])
    return {case: sum(v) / len(v) for case, v in by_case.items()}


def compare(rows_a: list[dict], rows_b: list[dict]) -> dict:
    """Paired comparison: the same cases under A and B, difference per case, then its mean."""
    a, b = per_case(rows_a), per_case(rows_b)
    shared = sorted(set(a) & set(b))
    diffs = [b[c] - a[c] for c in shared]
    if not diffs:
        return {"cases": 0, "mean_diff": 0.0, "ci95": (0.0, 0.0)}
    mean = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((d - mean) ** 2 for d in diffs) / (len(diffs) - 1)) if len(diffs) > 1 else 0.0
    half = 1.96 * sd / math.sqrt(len(diffs))
    return {"cases": len(diffs), "mean_diff": mean, "ci95": (mean - half, mean + half),
            "better": [c for c in shared if b[c] > a[c]], "worse": [c for c in shared if b[c] < a[c]]}


# ---- command line ----------------------------------------------------------------

def _read_rows(path: str) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def _print_summary(s: dict) -> None:
    low, high = s["ci95"]
    print(f"pass rate {s['pass_rate']:.0%} ({s['passed']}/{s['scored']} scored), 95% CI {low:.0%}-{high:.0%}, "
          f"noise floor ±{s['noise_floor']:.0%}")
    print("by tag: " + ", ".join(f"{tag} {rate:.0%}" for tag, rate in s["by_tag"].items()))
    print(f"status: {s['status']} | agent ${s['cost_usd']:.4f} | judge ${s['judge_usd']:.4f}")


def _option(argv: list[str], name: str, default: str | None = None) -> str | None:
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def main(argv: list[str]) -> int:
    cases = load_cases()
    if "--audit" in argv:
        library = Library(MemoryStore(Path(tempfile.mkdtemp()) / "m.json"))
        problems = audit_cases(cases, {chunk.id for chunk in library.kb.chunks})
        tags = Counter(tag for case in cases for tag in case["tags"])
        print(f"{len(cases)} cases | tags: " + ", ".join(f"{t} {n}" for t, n in sorted(tags.items())))
        print("\n".join(problems) or "no problems found")
        return 1 if problems else 0
    if "--smoke" in argv:
        oracle_fails, null_passes = smoke(cases)
        print(f"oracle (reference answers): {len(cases) - len(oracle_fails)}/{len(cases)} pass  {oracle_fails or ''}")
        print(f"null (empty answers):       {len(null_passes)}/{len(cases)} pass  {null_passes or ''}")
        return 1 if oracle_fails or null_passes else 0
    if "--compare" in argv:
        i = argv.index("--compare")
        result = compare(_read_rows(argv[i + 1]), _read_rows(argv[i + 2]))
        low, high = result["ci95"]
        print(f"B - A: {result['mean_diff']:+.0%} per case, 95% CI {low:+.0%} to {high:+.0%} over {result['cases']} cases")
        print("real difference" if low > 0 or high < 0 else "within noise: do not decide on this")
        print(f"better in B: {result.get('better')}\nworse in B:  {result.get('worse')}")
        return 0
    if "--report" in argv:
        _print_summary(summarize(_read_rows(_option(argv, "--report"))))
        return 0
    if "--run" in argv:
        import anthropic

        reps = int(_option(argv, "--reps", "1"))
        level = _option(argv, "--effort", "low")
        rows, errors = run_suite(anthropic.Anthropic(), cases, reps=reps, effort_level=level,
                                 use_judge="--judge" in argv)
        RESULTS.mkdir(exist_ok=True)
        out = RESULTS / f"{level}.jsonl"
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        if errors:
            out.with_suffix(".errors.jsonl").write_text(
                "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in errors), encoding="utf-8")
        _print_summary(summarize(rows))
        print(f"{len(errors)} infrastructure errors | rows: {out}")
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))
