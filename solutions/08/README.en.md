<p align="center"><b>English</b> · <a href="README.md">العربية</a></p>

# Lesson 08 exercise solutions

<img src="../../assets/mascot/thumbs-up.gif" alt="The course mascot giving a thumbs up" width="150" align="right">

## Exercise 1: can you rely on it?

The solution is in [`ex1_reliability.py`](ex1_reliability.py). Two questions about the same rows:

```text
pass@k  = cases where at least one of k tries passed / cases
pass^k  = cases where all k tries passed            / cases
```

1. **Collect each case's tries** from scored rows only. An unscored try (an outage or a timeout) counts as neither a pass nor a fail.
2. **A case with fewer than k tries is left out**, so a case tried twice is never compared with one tried three times.
3. **The flaky cases** are those that passed sometimes and failed sometimes: the difference between the two groups. Read their transcripts first; they usually point to a vague instruction or a misunderstood tool.
4. **At k = 1 the two numbers are equal**, and as k grows they move apart if the agent is flaky. An assistant that answers members all day needs a high `pass^k`, not only `pass@k`.

## Exercise 2: a judge the order cannot fool

The solution is in [`ex2_pairwise.py`](ex2_pairwise.py). Three points:

1. **Ask twice, with the order swapped:** once with answer A shown first, once with answer B shown first, then turn "first" and "second" back into A and B.
2. **There is a winner only when both orders agree.** If they disagree the result is a tie: the judge was judging the position, not the content.
3. **`position_bias` measures the judge itself:** the share of pairs whose verdict flipped with the order. A judge that always says "first" scores 1.0; a steady judge scores 0.0. Any answer other than "first" or "second" is a grader error raised at once, not a failure of the agent.

## Exercise 3: think before you decide

**The answer to the project manager: "These numbers are not enough to decide. Give me an hour."** Why?

1. **The difference is one case:** 80% of 20 is 16 cases, and 85% is 17. One case can flip by chance on the next run.
2. **The noise floor is larger than the difference:** with 20 runs it is about `1 / √20`, roughly **±22 points**, and the difference is only 5.
3. **The two confidence intervals almost completely overlap:** `wilson(16, 20)` runs from about 58% to 92%, and `wilson(17, 20)` from about 64% to 95%.

And what do you run before deciding?

1. **Repeat every case three times or more** for both versions, on the same cases.
2. **Run the paired comparison** (`--compare`). If the interval of the difference does not contain zero, the improvement is real; otherwise it is within noise.
3. **Read the cases that got worse**, even if the average went up: a change that fixes three cases and breaks one safety case (such as saving a password) does not ship.
4. **Look at the cost and the infrastructure errors:** longer instructions can raise the cost, and a run full of infrastructure errors is not fit for a comparison at all.

---

<p align="center"><a href="../../docs/en/08-evaluation/README.md">Back to Lesson 08</a></p>
