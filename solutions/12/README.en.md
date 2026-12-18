<p align="center"><b>English</b> · <a href="README.md">العربية</a></p>

# Lesson 12 exercise solutions

<img src="../../assets/mascot/thumbs-up.gif" alt="The course mascot giving a thumbs up" width="150" align="right">

## Exercise 1: release notes

The solution is in [`ex1_release_notes.py`](ex1_release_notes.py).

1. **The decision is in the title:** "ready to ship" or "NOT ready to ship" next to the version, so the reader knows the result from the first line.
2. **What blocks the release comes first:** failed checks are repeated in a "Blocked by" list before the table, so nobody hunts for them among the green rows.
3. **Then the full table,** because the passing checks are evidence too: whoever reviews the release sees what was checked.
4. **A pipe inside the details is escaped** (`\|`), otherwise the cell splits and the table breaks. A small detail that one test catches.

## Exercise 2: keep or roll back

The solution is in [`ex2_rollback.py`](ex2_rollback.py). The rules in order, most serious first:

1. **The canary failed:** roll back at once. Questions with known answers got a wrong answer or an error.
2. **An alert in the first 30 minutes:** roll back. The new deploy is the most likely cause, and rolling back is cheaper than investigating while members wait.
3. **An alert after that:** investigate. The cause may lie outside the new version.
4. **Nothing for 30 minutes and the canary passed:** keep.
5. **Otherwise:** watch; it's still early. And notice that `None` (the canary hasn't run yet) is not a pass: the function never says "keep" before it runs.

This function's value isn't in its difficulty but in being **written before the crisis**. At 3 a.m. nobody debates; they apply.

## Exercise 3: your project

There's no single solution here, but the signs of a good spec are always the same:

1. **The idea in its owner's words,** then users and their stories.
2. **Checkable requirements:** "answers from the library's files and names the passage" can be checked; "answers well" cannot.
3. **Out of scope written down:** what the assistant will not do, even if asked.
4. **Every task points to a requirement,** until `spec_check.py` says "ready to build: yes".
5. **Ten eval cases before any code:** including a question your files can't answer, and a case that asks for a behaviour next to one that forbids it.

---

<p align="center"><a href="../../docs/en/12-capstone/README.md">Back to Lesson 12</a></p>
