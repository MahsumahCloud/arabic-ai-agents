<p align="center"><b>English</b> · <a href="README.md">العربية</a></p>

# Lesson 11 exercise solutions

<img src="../../assets/mascot/thumbs-up.gif" alt="The course mascot giving a thumbs up" width="150" align="right">

## Exercise 1: the canary

The solution is in [`ex1_canary.py`](ex1_canary.py).

1. **Questions whose answers the club's files settle:** when hackathon registration closes, and the student fee. Each question has a list of accepted forms, as in the Lesson 08 cases (the attached and plain forms of "a week", and "25" in digits or in words).
2. **Whole-word matching** with `has_phrase` from Lesson 08: "25" does not match inside "125".
3. **The status code is part of the check:** a `503` or `502` reply fails, even if it holds text. The canary checks the whole real front door, not the agent alone.
4. **The request id is in every row,** so if the canary fails you find its line in the log at once.

Why aren't the tests enough? Because they run with a fake client. Only the canary sees the real key, the real model and the files that were actually deployed. And remember it costs a little on every run, so a few questions are enough.

## Exercise 2: an alert that doesn't flap

The solution is in [`ex2_steady_alert.py`](ex2_steady_alert.py). The idea is **hysteresis**: one threshold to enter the alert state, and another to leave it.

1. **It fires only after `fire_after` bad windows in a row.** One good window resets the count to zero.
2. **It clears only after `clear_after` good windows in a row.**
3. **`observe` returns a value only when the state changes** ("fire" or "clear"), so only a change reaches anyone's phone.

The test has a flapping series (bad, good, bad, good...) that never fires, then three bad windows in a row that fire exactly once.

## Exercise 3: think before you decide

"It stops a lot" is a description, not a reason. Before raising the budget tenfold, ask, and open the log:

1. **Where did the cost come from?** Sum `cost_usd` by hour. A sudden jump in one hour means a loop or an attack, not growth.
2. **Is one member asking a lot?** How many `429`s today? A member who repeats uses up what would serve dozens.
3. **Did the cost per question rise?** Compare `tokens_in` and `tokens_out` with last week. A change to the system prompt or the context size (Lesson 07) can double it.
4. **How many `truncated`?** Cut-off answers are paid in full and don't help the member.
5. **Is the model right for the job?** A cheaper model or lower effort may be enough for many questions, and you prove that with evaluation (Lesson 08), not with an impression.

If real use has genuinely grown, raise the budget in steps, with an alert at 80% of it.

---

<p align="center"><a href="../../docs/en/11-deploy-monitor/README.md">Back to Lesson 11</a></p>
