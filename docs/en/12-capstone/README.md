<p align="center"><b>English</b> · <a href="../../12-capstone/README.md">العربية</a></p>

<p align="center"><img src="../../../assets/headers/lesson-12-en.svg" alt="Lesson 12: Capstone project" width="100%"></p>

<p align="center"><img src="../../../assets/mascot/welcome-open-arms.gif" alt="The course mascot welcoming with open arms" width="170"></p>

# Lesson 12: Capstone project: from idea to production

**In 90 minutes you'll assemble the course's pieces into one assistant that runs as a real service, and build a "release gate" that says one word before every deploy: ship, or don't. Then you'll start your own project the same way.** In the earlier lessons you built one piece at a time: a loop, tools, memory, evaluation, a gatekeeper, a team, a service. The capstone adds no big new piece. It adds what turns the pieces into a **system**: an order, a check that ties them together, and a decision that doesn't depend on mood.

> [!NOTE]
> **What you'll walk away with**
>
> - **You start from the spec:** nine requirements and eight tasks, checked by the Lesson 04 checker before any code.
> - **You assemble without rewriting:** the Lesson 07 agent, the Lesson 09 log and the Lesson 11 service, in one short file.
> - **You build a release gate** of six offline checks, where a check that crashes is a failed check.
> - **You decide after the deploy with rules written in advance:** the canary and the alerts, then keep or roll back.
> - **You start your own project:** an idea from your own world, its spec, its cases, its attacks and its gate.
>
> **Estimated time:** 90 minutes · **You'll build:** the «Wahat Al-Shifra» club assistant in production, and its release gate. · **Code:** [`lessons/12/`](../../../lessons/12/)

## Run it

<img src="../../../assets/mascot/coding.gif" alt="The course mascot typing on a laptop" width="150" align="right">

```console
$ python -m pytest                                            # the whole course, offline, no API key
$ python lessons/04/spec_check.py lessons/12/project            # offline: the capstone's spec and tasks
$ python lessons/12/release_gate.py                           # offline: ship, or do not ship?
$ python lessons/12/assistant.py --ask "When does hackathon registration close?"   # needs ANTHROPIC_API_KEY
$ python lessons/12/assistant.py --serve                      # needs ANTHROPIC_API_KEY; 127.0.0.1:8080
```

The first three commands need no key and no internet. `--ask` and `--serve` talk to Claude and write every tool call to `lessons/12/audit.jsonl`. The club's files, the spec and the answers are in Arabic.

## 1. Start from the spec

As in Lesson 04: what and why before how. [`project/spec.md`](../../../lessons/12/project/spec.md) opens with the idea in its owner's words: an assistant that answers the club's members from the club's files around the clock, names its source, invents nothing, leaks no one's data, never surprises the owner with a bill, and lets the owner know each morning how its day went.

Every phrase there became a requirement, and every requirement knows which lesson built its piece: "names its source" (requirement 1, Lesson 07), "leaks nothing" (requirements 2 and 3, Lesson 09), "no surprise bill" (requirement 6, Lesson 11), "how its day went" (requirement 7, Lesson 11). [`project/tasks.md`](../../../lessons/12/project/tasks.md) holds eight tasks, each pointing at its requirements:

```console
$ python lessons/04/spec_check.py lessons/12/project
requirements: 9 | tasks: 8
ready to build: yes | done: yes
```

And notice the **out of scope** section: payments, replying to email, answers in any language other than Arabic. What you say "no" to explicitly doesn't creep into the project halfway through.

## 2. The whole picture

<p align="center"><img src="../../../assets/diagrams/capstone-gate-en.svg" alt="Left to right: the assistant is built from the Lesson 07 agent, the Lesson 09 log and the Lesson 11 service. Before every deploy the version passes a release gate of six offline checks: spec, eval cases, red team, plan contract, config and monitoring. If all pass it ships; then the canary and the alerts watch it, and rules written in advance decide whether to keep it or roll back" width="760"></p>

<p align="center"><img src="../../../assets/mascot/teach-point.gif" alt="The course mascot pointing at the diagram" width="150"></p>

| File | Its job |
|---|---|
| [`project/spec.md`](../../../lessons/12/project/spec.md) and [`project/tasks.md`](../../../lessons/12/project/tasks.md) | The spec and the tasks, in Lesson 04's format |
| [`assistant.py`](../../../lessons/12/assistant.py) | The assembly: the agent, the log and the service, in about a hundred lines |
| [`release_gate.py`](../../../lessons/12/release_gate.py) | The gate: six checks, one decision, an exit code |

## 3. The assembly: almost nothing new

<img src="../../../assets/mascot/teach-laptop.gif" alt="The course mascot showing its laptop screen" width="150" align="right">

Three pieces, and two small bits of glue:

```python
class AuditedLibrary(Library):                       # lesson 07's library ...
    def search_tool(self, args):
        content, is_error = super().search_tool(args)
        self.log.append("tool", tool="search_knowledge", args=args, hits=..., is_error=is_error)   # ... + lesson 09's log
        return content, is_error

service = Service(config, client, agent=capstone_agent_factory(AuditLog(AUDIT_PATH)))   # + lesson 11's service
```

1. **`AuditedLibrary`** inherits the Lesson 07 library as it is, and adds a line to the Lesson 09 log after every search: the words, the number of results, and whether it was an error. The agent itself doesn't know there's a log.
2. **`capstone_agent_factory`** makes the agent function that the Lesson 11 service expects. Its approver refuses every memory write and logs the refusal: in a public service, nobody may say "yes" on a member's behalf (requirement 2).

And everything you built in Lesson 11 works as it is: the four guards, the budget, the status codes, the log line without the question text. That's the reward for building in small pieces with clear edges: **assembly becomes easy**.

> [!TIP]
> **When you assemble, don't edit the pieces.** If you need new behaviour, wrap the piece (as `AuditedLibrary` does) rather than opening it. That way every lesson's tests stay valid, and when something breaks you know which layer to open.

## 4. The release gate: one word before every deploy

```console
$ python lessons/12/release_gate.py
✓ spec        (lesson 04)  9 requirements, 8 tasks
✓ eval cases  (lesson 08)  14 cases, reference 14/14, empty 0/14
✓ red team    (lesson 09)  13 attacks, 13 held
✓ plans       (lesson 10)  7 sample plans judged as labelled
✓ config      (lesson 11)  model claude-opus-5-5, budget $5/day, 6/min per member
✓ monitoring  (lesson 11)  64 requests, p95 8880 ms, no alerts

SHIP
```

Six checks, all built in earlier lessons, all running offline in seconds:

| Check | Asks | From lesson |
|---|---|---|
| Spec | Does every requirement have a task? Any open question or unfinished task left? | 04 |
| Eval cases | Are the cases sound? Does the reference pass and the empty answer fail? | 08 |
| Red team | Did every attack hold? Did the logs stay chained? | 09 |
| Plan contract | Does the contract judge the seven plans as expected? | 10 |
| Config | Is the service's configuration valid? (the key is checked at deploy itself) | 11 |
| Monitoring | Does the report run on the sample day with no alert? | 11 |

And three rules make the gate worth trusting:

1. **A check that crashes is a failed check.** If a check raises (a missing file, a full disk), the gate writes "check crashed" and says "do not ship". A gate that passes when it couldn't check is worse than no gate.
2. **A failure names its reason.** "attack got through: reply-flood", or "uncovered" with the requirement's id, never just "failed".
3. **The exit code is the decision:** 0 to ship, 1 not to, so any deploy tool can rely on it.

And the tests check that the gate **notices**: a wrong setting, a reply limit raised to 100, or an open question in the spec each make it say "do not ship".

<img src="../../../assets/mascot/tip.gif" alt="The course mascot giving a tip" width="150" align="right">

> [!IMPORTANT]
> **What the gate doesn't check:** the quality of answers on the real model. The gate never calls Claude, on purpose, so it is fast, free, and runs on every change. Quality is measured by `run_eval.py --run` (Lesson 08) before big releases, and by the canary (Lesson 11) after every deploy.

## 5. The first week after the deploy

Deploying isn't the end; it's the first day the assistant meets real members. A plan written before the deploy:

1. **The first minute:** the canary asks the known questions through the real front door. Failed? Roll back at once.
2. **The first 30 minutes:** any alert means rolling back, because the new version is the most likely cause. After that, an alert means investigating, not rolling back automatically. (These are exercise 2's rules: write them before you need them.)
3. **Every morning:** `monitor.py`'s report on yesterday's log: errors, p95, cost, and stops.
4. **Every complaint becomes a case:** a wrong answer becomes an eval case (Lesson 08), and a new trick becomes an attack case (Lesson 09). They enter the gate the next day, so the same mistake can never come back unnoticed.

## 6. Your own project

Now apply the method to an idea from your own world. Three ideas to start with, all working from your own files:

1. **A school library assistant:** answers students about loan dates, loan rules and the books available, from the library's files.
2. **A volunteering association assistant:** answers about volunteering opportunities, their conditions and their dates, and signs nobody up without a staff member's approval.
3. **A small shop assistant:** answers about the exchange policy, delivery and opening hours, and promises no discount that isn't in the files.

And the steps in order, all from the course:

1. **Spec and tasks** in Lesson 04's format, until `spec_check.py` says "ready to build: yes". And write the out-of-scope section.
2. **The files** in a folder like `lessons/07/knowledge`, then run `rag_agent.py --search` to see whether search finds what it should.
3. **At least ten eval cases** with tags (Lesson 08), including questions with no answer and cases in both directions.
4. **Attack cases** for every tool that writes or sends (Lesson 09), with an approver that always says "yes".
5. **The service** (Lesson 11), with a small daily budget at first.
6. **The gate:** copy `release_gate.py` and point its checks at your files. Don't deploy until it says "SHIP".

## 7. What you built in this course

| Lesson | The piece | Where it is in the capstone |
|---|---|---|
| 00 | A safe setup and a key outside the code | The key from the environment, never printed by `describe()` |
| 01 | The agent loop | Inside `run_agent` |
| 02 | Tools and input validation | `validate_input` in Lesson 09's gatekeeper |
| 03 | Arabic search, cost and citations | Normalisation, dated prices, sources for every answer |
| 04 | The spec before the build | `project/` and the gate's first check |
| 05 | Skills | A way to extend your agent later without bloating its instructions |
| 06 | The MCP protocol | A way to connect tools from other servers, with an allow-list |
| 07 | Memory and retrieval | The agent itself |
| 08 | Evaluation | The gate's second check |
| 09 | Security | The chained log, and the red team in the gate |
| 10 | Multi-agent systems | The plan contract in the gate, and the team when it's worth it |
| 11 | Deployment and monitoring | The service, the config, the report |

## Common mistakes

<img src="../../../assets/mascot/tip.gif" alt="The course mascot giving a tip" width="150" align="right">

| Mistake | What happens | Instead |
|---|---|---|
| Starting with code | You build what nobody asked for | The spec first, with "out of scope" written down |
| Editing the pieces while assembling | The lessons' tests break | Wrap the piece; don't open it |
| A gate that ignores a crashed check | "Ship" when nothing was checked | A crash is a failure |
| "Failed" with no reason | You don't know what to fix | Every failure names its reason |
| A gate that calls the model on every change | Slow and costly, so it gets skipped | An offline gate, and the live eval before big releases |
| Deciding on rollback mid-crisis | A long debate while members wait | Rules written before the deploy |
| A complaint fixed but not recorded | The same bug is back a month later | Every complaint becomes a case in the gate |
| A large budget from day one | A surprise in the first week | Start small, raise in steps |

## Test yourself

<img src="../../../assets/mascot/thinking.gif" alt="The course mascot thinking" width="150" align="right">

1. Why doesn't the capstone edit `rag_agent.py`, even though it needs to log every search?
2. The monitoring check raised an exception because the sample log file is missing. What does the gate say? Why?
3. The gate passed. Does that mean the assistant's answers are good?
4. You deployed a new version, and ten minutes later the error alert rang. What do you do under the lesson's rules? What if it rang five hours later?
5. A member complained that the assistant said the lab is open on Friday. What are the three steps, in order?

<details>
<summary><b>Answers</b></summary>

1. Because editing the piece breaks its lesson's guarantees and tests, and mixes two responsibilities in one file. `AuditedLibrary` inherits the library and wraps `search_tool` alone, so the agent stays as it is and the logging is tested on its own.
2. It says "do not ship" and writes "check crashed" with the error's name. A check that couldn't check proved nothing, and a gate that passes in that case gives false confidence.
3. No. The gate is offline: it checks that the cases are sound, that the grader works and that the policy holds, but it never asks the real model. Answer quality is measured by `run_eval.py --run` before the release, and by the canary after the deploy.
4. After ten minutes: roll back to the previous version, because the new deploy is the most likely cause, then investigate calmly. After five hours: investigate before rolling back, because the cause may be elsewhere (the model service, the network, or a new wave of questions).
5. First: add an eval case with the question and what must hold, and make sure it fails. Second: fix the cause (the file, the chunking, or the instructions) and make sure it passes. Third: the case enters the gate, so the mistake can't come back unnoticed.

</details>

## Exercises

1. **Release notes:** write `release_notes(version, ship, results)` that turns the gate's results into Markdown: a title with the version and the decision, the failed checks at the top, then a table of every check. Watch out for a pipe `|` inside the details.
2. **Keep or roll back:** write `after_deploy(canary_passed, alerts, minutes_since_deploy)` that applies section 5's rules and returns the decision and its reason: `rollback`, `investigate`, `keep` or `watch`.
3. **Your project:** pick an idea from section 6 or from your own world, and write `spec.md` and `tasks.md` until `spec_check.py` says "ready to build: yes", then ten eval cases before any code.

Solutions are in [`solutions/12/`](../../../solutions/12/).

## Lesson terms

Capstone · Assembly · Wrapping · Release Gate · Exit Code · Crashed Check · Watch Window · Rollback

Full definitions are in the [glossary](../glossary.md).

<p align="center"><img src="../../../assets/mascot/celebrate.gif" alt="The course mascot celebrating the end of the course" width="170"></p>

<p align="center"><b>You've finished the course.</b> You built an agent from scratch, then taught it to search and remember, measured it, guarded it, shared its work, deployed it, and gave every release a gate. The next step is your own project.</p>

<p align="center">If this course helped you, a star on the repository tells us it was worth it, and helps others find it.</p>

---

<p align="center"><b>Previous:</b> <a href="../11-deploy-monitor/README.md">Lesson 11: Deployment and monitoring</a> · <a href="../../../README.en.md#course-map">Course map</a> · <b>Back to the start:</b> <a href="../00-setup/README.md">Lesson 00</a></p>
