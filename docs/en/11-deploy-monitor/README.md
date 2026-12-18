<p align="center"><b>English</b> · <a href="../../11-deploy-monitor/README.md">العربية</a></p>

<p align="center"><img src="../../../assets/headers/lesson-11-en.svg" alt="Lesson 11: Deployment and monitoring" width="100%"></p>

<p align="center"><img src="../../../assets/mascot/welcome-wave.gif" alt="The course mascot waving hello" width="170"></p>

# Lesson 11: Deployment and monitoring: the agent when you're not at the screen

**In 60 minutes you'll turn the Lesson 07 agent into a small web service: configuration checked at start-up, four guards in front of every question, a clear status code for each kind of failure, one log line per request, and numbers and alerts that tell you what happens while you sleep.** On your laptop, you write the question, you see the error, you pay. On a server, members you don't know ask at hours when you're not awake, and every minute has a cost. The difference isn't in the agent; it's in everything around it.

> [!NOTE]
> **What you'll walk away with**
>
> - **You check the configuration at start-up:** a typo in the model name stops the deploy, not the tenth member's question.
> - **You build the service as one function** that's tested with no network, with a thin HTTP layer around it from the Python standard library.
> - **You put four guards in place:** the request's shape, a per-member limit, a daily budget, and a call with a timeout.
> - **You give every failure its own code:** busy, timeout, outage, or your own bug, and you never show a member a stack trace.
> - **You write one log line per request** without the question's text, with a request id the member can send you.
> - **You compute what matters:** error rate, p50 and p95, cost against budget, and rare alerts that mean something.
>
> **Estimated time:** 60 minutes · **You'll build:** the «Wahat Al-Shifra» club assistant as a service, with health, readiness and metrics routes. · **Code:** [`lessons/11/`](../../../lessons/11/)

## Run it

<img src="../../../assets/mascot/coding.gif" alt="The course mascot typing on a laptop" width="150" align="right">

```console
$ python -m pytest tests/test_lesson11.py                     # offline, no API key (one test opens a local port)
$ python lessons/11/config.py                                 # offline: check your environment
$ python lessons/11/monitor.py lessons/11/sample_log.jsonl    # offline: the report for a sample day
$ python lessons/11/server.py --check                         # offline: validate the configuration and exit
$ python lessons/11/server.py                                 # needs ANTHROPIC_API_KEY; listens on 127.0.0.1:8080
$ curl -s -X POST localhost:8080/ask -H 'Content-Type: application/json' -d '{"question": "When does hackathon registration close?"}'
```

The first four commands need no key and no internet. The server listens on `127.0.0.1` only, so nobody outside your machine can reach it. `sample_log.jsonl` is a made-up day for practice, not a real log. The club's files are in Arabic, and so are the answers.

## 1. What changes when the agent leaves your laptop?

Four things that weren't a problem while you were experimenting:

1. **Nobody is watching:** the error you used to read in the terminal now happens at 3 a.m. If it isn't written down somewhere, it didn't happen.
2. **Many members:** one member repeating a question a hundred times can use up everyone's share, and maybe the month's budget.
3. **Money is running:** every question has a cost. A service that doesn't know what it spent today doesn't know when to stop.
4. **Everything fails sometimes:** the network, the model service, a timeout, your own bug. The difference between a good service and a bad one isn't that it never fails, but how it fails.

## 2. The whole picture

<p align="center"><img src="../../../assets/diagrams/service-flow-en.svg" alt="Left to right: the member sends a question through a reverse proxy that handles encryption, to a small server built on the Python standard library. Inside the service, four guards in order: size and shape, a per-member rate limit, today's budget, then the call to the Lesson 07 agent with a timeout. Every request becomes a log line without the question text; from it come the numbers, and from those, a rare alert that means something" width="760"></p>

<p align="center"><img src="../../../assets/mascot/teach-point.gif" alt="The course mascot pointing at the diagram" width="150"></p>

| File | Its job |
|---|---|
| [`config.py`](../../../lessons/11/config.py) | Configuration from environment variables, all checked at start-up |
| [`service.py`](../../../lessons/11/service.py) | The whole service in `Service.handle()`: routes, guards and the log |
| [`server.py`](../../../lessons/11/server.py) | A thin HTTP layer from the Python standard library, and a clean shutdown |
| [`monitor.py`](../../../lessons/11/monitor.py) | From log lines to numbers, and from numbers to alerts |
| [`sample_log.jsonl`](../../../lessons/11/sample_log.jsonl) | A made-up day of 64 requests, to practise reading |

## 3. Configuration that fails at start-up

Everything the service needs comes from environment variables: `AGENT_MODEL`, `AGENT_EFFORT`, `PORT`, `DAILY_BUDGET_USD`, `RATE_PER_MINUTE`, `MAX_QUESTION`, `TIMEOUT_S`, and the API key. `load_config` checks **all** of them and gathers the problems into one list, so you see every mistake at once, not one after another:

```console
$ AGENT_MODEL=claude-opus-55 PORT=eighty python lessons/11/server.py --check
config error: AGENT_MODEL='claude-opus-55' is not one of ['claude-haiku-5-5', 'claude-opus-5-5', 'claude-sonnet-5-5']
config error: PORT='eighty' is not a int
```

Two rules for the key: **it is read from the environment** (from the server's secret store, never from a file in the repository), and **it is never printed**. `describe()` says only "set" or "missing", and that's what appears in `/readyz` and in the start-up line.

## 4. The service is one function

<img src="../../../assets/mascot/teach-laptop.gif" alt="The course mascot showing its laptop screen" width="150" align="right">

```python
status, body = service.handle("POST", "/ask", b'{"question": "..."}', client_id="member-17")
```

All of the service's logic is in `handle`: a request comes in, a status code and a JSON body come out. `server.py` only moves bytes between the network and this function, refuses any body larger than 8 KB before reading it, and stops quietly on `SIGTERM` once the requests in flight have finished.

Why the split? Because every test in the lesson talks to `handle` directly, with a fake client and a fake clock, with no network and no waiting. Only one test opens a real local port, to check the thin layer really is thin.

And four routes:

| Route | Asks | Calls the model? |
|---|---|---|
| `GET /healthz` | Is the process alive? | No |
| `GET /readyz` | Can it serve right now? (config valid, budget left) | No |
| `GET /metrics` | How is it doing? The numbers and the alerts | No |
| `POST /ask` | The question itself | Yes |

The difference between "alive" and "ready" matters: a service that has spent today's budget is **alive** (don't restart it), but **not ready** (don't send it new questions).

## 5. Four guards in front of every question

1. **Size and shape:** JSON with a string `question` of 1 to `MAX_QUESTION` characters. A bad request gets `400` and costs nothing.
2. **A limit per member:** `TokenBucket` gives each member `RATE_PER_MINUTE` tokens a minute, refilled gradually and never stored beyond that, and each question takes one token. A member who repeats gets `429`, and everyone else is unaffected.
3. **Today's budget:** the service adds up each question's cost from `usage`. Once it reaches `DAILY_BUDGET_USD`, every new question gets `503` with a clear message until midnight UTC, and `/readyz` says "not ready". This is the **circuit breaker**: a runaway loop or an attack cannot turn your bill into a surprise.
4. **The call:** the client is created with `timeout=TIMEOUT_S` and `max_retries=2`, so the Anthropic library itself retries when retrying can help, and we write no retry loop of our own.

When the call fails, each kind gets its own code, the most specific first:

| Error from the library | Code | To the member |
|---|---|---|
| `RateLimitError` | 503 | "The service is busy, try again shortly" |
| `APITimeoutError` | 504 | "The answer took longer than allowed" |
| `APIConnectionError` | 502 | "The AI service could not be reached" |
| `APIStatusError` with status 500 or above | 502 | As above |
| Anything else, including a `400` from the API | 500 | "Unexpected error, send us the request id" |

<img src="../../../assets/mascot/tip.gif" alt="The course mascot giving a tip" width="150" align="right">

> [!WARNING]
> **`APITimeoutError` is a subclass of `APIConnectionError` in the library.** If you checked for the outage first, every timeout would become an "outage" and you would never see a 504. The order is part of being correct, and the tests have a case for every row of the table.

And look at the last row: a `400` from the API means our own request is wrong (an invalid parameter, say), so it's our bug and deserves a 500 and an alert, not a "please try again".

## 6. One log line per request

```json
{"time": "2026-12-17T09:14:02+00:00", "request_id": "4f0c9a1e2b77", "route": "/ask", "method": "POST",
 "question_chars": 31, "cost_usd": 0.0262, "tokens_in": 4100, "tokens_out": 490, "stop": "done",
 "status": 200, "latency_ms": 5210}
```

1. **One line, JSON:** read by a program, not only by a person. `monitor.py` reads these very lines.
2. **No question text:** we write only its length. Members' questions may hold names, numbers and private matters, and logs are read, copied and kept for a long time. What you don't need, you don't write (Lesson 09).
3. **The request id goes back to the member:** in every reply, error replies included. When a member says "it gave me an error", they send the id and you find their line in seconds.
4. **The reason is written down:** `reason` for refusals (`rate_limited`, `budget`, ...), `error` for the error's name, and `stop` for how the agent stopped.

## 7. Numbers and alerts

```console
$ python lessons/11/monitor.py lessons/11/sample_log.jsonl
requests    64
ok          58
rejected    {'rate_limited': 3, 'bad_question': 1}
errors      {'APIConnectionError': 2}
error_rate  0.0312
p50_ms      4984
p95_ms      8880
stops       {'truncated': 1}
cost_usd    1.500832

no alerts
```

1. **The error rate counts 5xx only:** a `429` or `400` refusal is protection working, not an outage.
2. **p50 and p95 by nearest rank:** half the members waited 5 seconds or less, and 95% of them 8.9 seconds or less. An average hides the slow ones; a percentile shows them.
3. **Stops on their own:** `truncated` is neither a network error nor a full success. If it rises, `max_tokens` or the questions need a look.
4. **An alert is rare and means something:** errors above 5%, p95 above 20 seconds, or 80% of the budget. And the rate rules don't run below 20 requests: one error in one request at dawn is not "100% errors". Try `monitor.py sample_log.jsonl 0.5` to see the budget alert.

> [!TIP]
> **An alert that rings every hour is read by nobody a week later.** If an alert rang and you did nothing, delete it or change its threshold. Exercise 2 builds an alert that doesn't flap.

## 8. A checklist before you deploy

1. **The key is in the server's secret store,** not in a file in the repository, and `server.py --check` says `"api_key": "set"`.
2. **The service sits behind a reverse proxy that handles HTTPS,** and listens on `127.0.0.1` only. No port exposed to the internet.
3. **An ordinary user, not an administrator:** the process doesn't run as root.
4. **Tests, evaluation and the red team are all green:** `pytest`, `run_eval.py --smoke` from Lesson 08, and `redteam.py` from Lesson 09.
5. **A written daily budget** and dated prices (this lesson's prices are from December 2026: check the pricing page).
6. **A canary after every deploy** (exercise 1), and a plan to go back to the previous version if it fails.

## Common mistakes

<img src="../../../assets/mascot/tip.gif" alt="The course mascot giving a tip" width="150" align="right">

| Mistake | What happens | Instead |
|---|---|---|
| Reading config at first use | The error shows up at the tenth member | Check everything at start-up |
| Printing the key "to be sure" | The key lives in the logs forever | "set" or "missing" only |
| Logic inside the HTTP handler | You can only test it with a network | A `handle` function and a thin handler |
| No per-member limit | One member uses up everyone's share | A token bucket per member |
| No daily budget | One loop makes the month's bill | A circuit breaker and `503` until tomorrow |
| A retry loop of your own | Retries stacked on the library's retries | `max_retries` on the client |
| Every failure is `500` | Neither you nor the member knows what happened | A code per kind, most specific first |
| A stack trace in the reply | Server details shown to everyone | A clear message and a request id |
| Question text in the log | Members' data in every backup | The length only |
| An alert on every error | Nobody reads the alerts | A minimum number of requests, and rare alerts |

## Test yourself

<img src="../../../assets/mascot/thinking.gif" alt="The course mascot thinking" width="150" align="right">

1. What's the difference between `/healthz` and `/readyz`? What does each say after the budget runs out?
2. A member sent 10 questions in a minute with `RATE_PER_MINUTE=6`. What happens? What happens to another member in the same minute?
3. Why do we check `APITimeoutError` before `APIConnectionError`?
4. The API returned `400`. Why do we answer the member with `500`, not `400`?
5. Today's log has only three requests, two of which failed. Does the error alert ring? Why?

<details>
<summary><b>Answers</b></summary>

1. `/healthz` asks whether the process is alive; `/readyz`, whether it can serve right now. After the budget runs out: `/healthz` says 200 (don't restart it; it won't fix anything), and `/readyz` says 503 (don't send it questions until tomorrow).
2. Roughly the first six questions pass (the bucket starts full with six tokens and refills gradually), then the rest get `429` with "wait a minute". The other member isn't affected, because each member has their own bucket.
3. Because in the library `APITimeoutError` is a subclass of `APIConnectionError`. If we checked the broader class first, every timeout would become an "outage" with code 502, and 504 would never appear.
4. Because a `400` from the API means **our** request is wrong, not the member's. The member's question was fine and passed our guards. The bug is ours, so it's a 500 that deserves fixing, not a request for the member to try again.
5. No. The error-rate rule doesn't run below 20 requests, because two failures out of three are noise, not a pattern. But both lines are in the log, and you can read them. Only the budget alert runs whatever the number of requests.

</details>

## Exercises

1. **The canary:** after every deploy, send questions with known answers through the service's real front door, and check the answers with Lesson 08's whole-word matching. Write `run_canaries(ask)` that returns "all passed?" and one row per question with the status, the matched phrase and the request id.
2. **An alert that doesn't flap:** the rule "p95 above 20 seconds", checked every five minutes, rings, goes quiet and rings again when latency hovers near the limit. Write `SteadyAlert`, which fires only after `fire_after` bad windows in a row, and clears only after `clear_after` good windows in a row.
3. **Think before you decide:** your team wants to raise `DAILY_BUDGET_USD` from 5 to 50 because the service "stops a lot". What questions do you ask, and which log lines do you read, before you agree?

Solutions are in [`solutions/11/`](../../../solutions/11/).

## Lesson terms

Environment Variables · Fail Fast at Start-up · Liveness Check · Readiness Check · Token Bucket · Circuit Breaker · Timeout · Status Code · Structured Log · Request ID · Percentile · Alert · Canary

Full definitions are in the [glossary](../glossary.md).

<p align="center"><img src="../../../assets/mascot/celebrate.gif" alt="The course mascot celebrating the end of the lesson" width="170"></p>

<p align="center">If this lesson helped you, a star on the repository tells us it was worth it, and helps others find it.</p>

---

<p align="center"><b>Previous:</b> <a href="../10-multi-agent/README.md">Lesson 10: Multi-agent systems</a> · <a href="../../../README.en.md#course-map">Course map</a> · <b>Next:</b> <a href="../12-capstone/README.md">Lesson 12: Capstone project</a></p>
