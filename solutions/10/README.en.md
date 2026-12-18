<p align="center"><b>English</b> · <a href="README.md">العربية</a></p>

# Lesson 10 exercise solutions

<img src="../../assets/mascot/thumbs-up.gif" alt="The course mascot giving a thumbs up" width="150" align="right">

## Exercise 1: one task in two outfits

The solution is in [`ex1_merge_overlaps.py`](ex1_merge_overlaps.py).

1. **Compare words after normalisation:** `query_terms` from Lesson 03 drops diacritics, unifies alef, removes the "al-" prefix and stop words like "how much" and "what". Then we compute **Jaccard**: shared words divided by all words.
2. **A prefix Lesson 03 missed:** the Arabic "for the students" keeps its "lil-" prefix, so it never matches "students". The solution strips that prefix. A small test found it: the two student-fee questions in the tests scored 0.4 before the fix and 0.75 after it.
3. **Merging keeps the order:** the first task stays, and the second is recorded in `merged` under the task that absorbed it, so you know why there are fewer workers.
4. **The threshold is a choice:** 0.5 merges rephrasings and does not merge "student fees" with "lab booking". Raise it if the solution merges questions that really differ.

## Exercise 2: retry only what failed

The solution is in [`ex2_retry_failed.py`](ex2_retry_failed.py).

1. **A usable report is left alone:** `usable` means no error, a normal stop, and a non-empty answer. Everything else is retried.
2. **One retry per task** by default: an error that happened twice is usually not chance, and a third try wastes money.
3. **The budget counts what was actually spent,** including the workers' first runs. If the budget is already used up, no task is retried, and the join names the missing part as in the lesson.

## Exercise 3: think before you build

**The answer: no, not for every message.** Replying to one message is **sequential** work: you don't look up the member before reading their message, and you don't write the reply before knowing who they are. Parallelism doesn't help, the cost grows, and there is new talk between workers that needs fencing.

When does a team make sense there? When **many independent messages** arrive: each message goes to a worker that replies to it alone, with a context holding only that message. A hidden security benefit: the planted message sits in its own worker's context only, so the other workers never read it and it never sees their data. The Lesson 09 gatekeeper still wraps every worker, and every reply is still approved.

---

<p align="center"><a href="../../docs/en/10-multi-agent/README.md">Back to Lesson 10</a></p>
