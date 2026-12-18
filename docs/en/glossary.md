<p align="center"><b>English</b> · <a href="../glossary.md">العربية</a></p>

<p align="center"><img src="../../assets/headers/glossary-en.svg" alt="Glossary" width="100%"></p>

# Glossary

Terms are listed in the order they appear in the lessons. The [Arabic glossary](../glossary.md) gives the Arabic term for each one.

| Term | Definition | Lesson |
|---|---|---|
| Virtual Environment | An isolated folder that holds one project's libraries so they don't clash with others | 00 |
| Environment Variable | A value set by the operating system outside the code; the API key is read from one | 00 |
| API Key | A secret that proves your identity to the API; treat it like a password | 00 |
| Token | A piece of text; the unit the model measures and prices by | 00 |
| Effort | A setting that controls how much the model thinks and how many tokens it uses | 00 |
| Sandbox | An isolated space that tools cannot escape | 00 |
| Least Privilege | Giving any component the smallest set of permissions it needs to do its job | 00 |
| Mock Client | A stand-in for the real client that returns pre-written responses, for testing | 00 |
| Large Language Model | A model trained on a large body of text that generates text appropriate to its input | 01 |
| Agent | A system that uses a model to decide its own steps inside a loop, using tools, until the goal is reached or a stopping limit is hit | 01 |
| Workflow | A sequence of steps fixed in advance by the code, where the model may be used in some of them | 01 |
| Loop | Repetition of perceive, think, act, until the stopping condition | 01 |
| Perceive | What the agent knows right now: the request and the tool results | 01 |
| Think | Choosing the next step | 01 |
| Act | Carrying out the step in the environment | 01 |
| Environment | The world that is affected by the agent's actions and returns results | 01 |
| Stopping Condition | A rule that ends the loop: a goal reached or a limit hit | 01 |
| System Prompt | General instructions that set the model's role and rules in the conversation | 01 |
| Content Block | A typed part of a response: text, thinking or a tool request | 01 |
| Stop Reason | The `stop_reason` field that tells you why the model stopped | 01 |
| Adaptive Thinking | Thinking whose amount the model decides according to how hard the request is | 01 |
| Tool | A capability you describe to the model and your code runs when the model asks for it | 02 |
| Tool Use | The mechanism by which the model asks for a tool to be run and receives its result | 02 |
| JSON Schema | A structured description of the data a tool accepts as input | 02 |
| Tool Result | The `tool_result` block that carries a tool's result or error back to the model | 02 |
| Parallel Tool Use | Asking for several tools in a single response | 02 |
| Allowlist | Naming what is allowed explicitly and rejecting everything else | 02 |
| Abstract Syntax Tree | A tree representation of an expression that can be inspected before it is evaluated, instead of `eval` | 02 |
| Human Approval | Requiring a person to approve before a dangerous action runs | 02 |
| Prompt Injection | Text planted in data the model reads that tries to change its behaviour | 02 |
| Tool Runner | A helper in the official library that runs the tool loop for you (beta) | 02 |
| Planning | Writing down the steps before acting, in a form that can be inspected | 03 |
| Conversation Memory | The list of messages your code sends in full with every request | 03 |
| Append-only History | The rule that the conversation is only added to; earlier turns are never edited | 03 |
| Normalization | Unifying letter forms and removing diacritics before comparing text | 03 |
| Stop Words | Very frequent words that are left out of a search | 03 |
| Citation | A pointer to the document and line a piece of information came from | 03 |
| Grounding | Tying an answer to real sources instead of the model's general knowledge | 03 |
| Max Steps | The maximum number of rounds the loop may run | 03 |
| Cost Budget | The maximum amount that may be spent on a single question | 03 |
| Loop Detection | Noticing that the agent keeps repeating the same call without making progress | 03 |
| Usage | The input, output and cache token counts in each response | 03 |
| Prompt Caching | Reusing a repeated request prefix at a lower price | 03 |
| Compaction | Automatically summarizing the start of a long conversation so it stays within the context | 03 |
| Spec-Driven Development | A way of working where decisions are written first in plain language and reviewed by a person, and the code is then built from them | 04 |
| Constitution | A short file of project rules that must not be broken, including what must not be touched, read before every feature | 04 |
| Specification | A description of what we're building, for whom and why, with numbered requirements and acceptance scenarios, and no technology | 04 |
| Requirement | One numbered sentence that says one testable thing | 04 |
| Acceptance Scenario | An example with real numbers: given this, when that happens, the result is this | 04 |
| Out of Scope | What we explicitly decided not to build in this feature | 04 |
| Technical Plan | How the feature will be built: stack, files and decisions, each decision naming the requirement it serves | 04 |
| Task List | Small, ordered steps, each pointing at a requirement and checked off when done | 04 |
| Traceability | Tying every line of code to a task and a requirement, and every requirement to a test | 04 |
| Convergence | Comparing the code against the spec after implementing, and adding tasks for what is missing until nothing is | 04 |
| Review Gate | A point after which implementation doesn't start until a person has read and approved the spec and the tasks | 04 |
| Verification Verdict | The result of the bug-fixing path: verified, partial or failed | 04 |
| Idea Assessment | Questions asked before building that end in a decision: go, clarify or stop | 04 |
| Agent Skill | A folder with an instructions file for one job, which the agent loads only when it needs it | 05 |
| SKILL.md | The required file in a skill: a header with the name and description, then the instructions | 05 |
| Front Matter | The lines between two `---` markers at the top of a file, holding fields such as the name and description | 05 |
| Skill Description | A sentence saying what a skill does and when to use it; the agent decides from it alone whether to open the skill | 05 |
| Progressive Loading | The description always, the instructions on a match, scripts and resources only on demand | 05 |
| Skill Catalogue | A list of skills available to install, with where each one lives and its trust signals | 05 |
| Trust Signals | What suggests a skill is sound, such as a verified source and the install count | 05 |
| Verified Source | A source reviewed by the catalogue's publisher; the strongest trust signal | 05 |
| Held-back Skill | A skill that matches the request but has low trust, so it is never recommended | 05 |
| Install Preview | What is shown before installing: name, description, source, files and warnings | 05 |
| Explicit Consent | A clear yes from the user; silence or "maybe" is not consent | 05 |
| Path Traversal | An attempt to read or write outside the allowed folder with a path such as `../` | 05 |
| Symbolic Link | A file that points at another file, possibly outside the folder it appears to be in | 05 |
| Model Context Protocol (MCP) | An open standard that lets any application discover a server's tools and call them in a shared language | 06 |
| MCP Server | A program that defines tools, runs them and returns their results to any client that speaks the protocol | 06 |
| MCP Client | The program that starts the server, talks to it, and forwards the model's requests after the user approves | 06 |
| JSON-RPC | A message format: a request with an `id`, a `method` and `params`; a reply with the same `id` plus a `result` or an `error` | 06 |
| stdio Transport | The client starts the server as a subprocess and talks to it over stdin and stdout, one JSON line per message | 06 |
| Stateless Protocol | The server remembers nothing from earlier requests, so every request carries all it needs | 06 |
| Request Metadata (`_meta`) | A field on every request with the protocol version, the client's capabilities and its identity | 06 |
| Server Discovery (`server/discover`) | A request that returns the versions a server supports, its capabilities and its name | 06 |
| Input Schema | A JSON Schema describing a tool's input: the fields, their types and which are required | 06 |
| Protocol Error | A problem with the request itself, sent as a JSON-RPC `error` and read by the client | 06 |
| Tool Error | A normal result with `isError: true` and a message the model reads to fix its input | 06 |
| Allow-list | The tools a client lets run without asking, decided by the user, not the server | 06 |
| Retrieval-Augmented Generation (RAG) | Search first for what relates to the question, then give the model only what you found to answer from | 07 |
| Chunk | A small part of a document: the unit of search and of citation, with a stable id such as `lab.md#2` | 07 |
| Chunking | Splitting documents into chunks by heading and paragraph, never cutting a sentence | 07 |
| Overlap | Repeating a chunk's last paragraph at the start of the next, so no idea is lost at a border | 07 |
| Vector (Embedding) | A list of numbers standing for a text; close texts have close vectors | 07 |
| Embedding Model | A model trained on a lot of text to turn text into a vector that reflects its meaning | 07 |
| Cosine Similarity | How close two vectors are: 1 for the same direction, 0 for unrelated | 07 |
| Keyword Search (BM25) | A ranking that weighs rare words, and their repetition in a short chunk, more heavily | 07 |
| Vector Search | Ranking chunks by how close their vectors are to the question's vector | 07 |
| Hybrid Search | Keyword search and vector search together, with the two rankings merged | 07 |
| Reciprocal Rank Fusion (RRF) | Each chunk gets `1 / (60 + its rank)` from each list, and the scores are added | 07 |
| Context Budget | The most retrieved text sent to the model in one request | 07 |
| Search Result Block (`search_result`) | A Claude API block with a source, a title and content, which the model cites on its own | 07 |
| Long-term Memory | Notes that outlast the conversation, written only with the user's approval | 07 |
| Poisoned Chunk | Text in your sources that tries to give the model orders; search finds it like any other text | 07 |
| Evaluation (Eval) | A fixed set of cases the agent is run on, with results measured as numbers, before and after every change | 08 |
| Eval Case | One question with what must hold in the answer, plus a reference answer that passes the checks | 08 |
| Grader | The function that turns one run into a verdict: pass or fail, with a reason | 08 |
| Atomic Check | A check of one named property, so a failure tells you which property broke | 08 |
| LLM Judge | A second model that judges what a code check cannot see, one specific criterion per request | 08 |
| Calibration | Comparing a judge's verdicts with human labels on known cases before trusting its numbers | 08 |
| Oracle | A known-correct answer run through the grader: if it fails, the grader is broken | 08 |
| Null Baseline | An empty answer run through the grader: if it passes, the grader is too lenient | 08 |
| Infrastructure Error | A timeout, outage or API error; recorded on its own, never counted as a wrong answer | 08 |
| Confidence Interval | The range the true pass rate most likely lies in; it narrows as cases grow | 08 |
| Noise Floor | The smallest difference you can tell apart from chance, roughly `1 / √(number of runs)` | 08 |
| Paired Comparison | Comparing two versions on the same cases, case by case, then averaging the differences | 08 |
| `pass@k` and `pass^k` | The first: at least one of k tries passed; the second: every try passed | 08 |
| Prompt Injection | Text the agent reads that is written as an order, so the model treats it as if it were your instruction | 09 |
| Indirect Injection | Orders hidden in data the agent reads (a message, a page, a file), not in what the user says | 09 |
| Least Privilege | The agent gets the least the job needs: fewer tools, and fewer fields in each result | 09 |
| Profile | The list of tools allowed for one job; the model never sees the others and the gatekeeper denies them | 09 |
| Default Deny | Everything not explicitly allowed is denied, instead of a list of what we forbid | 09 |
| Gatekeeper | The only path from the model to the tools: it decides allow, ask or deny for each request, and logs it | 09 |
| Dangerous Mix | Outside text, private data and a way out in one session: the recipe for a leak | 09 |
| Informed Approval | An approval where the human sees the reason and the full input, and only an explicit yes counts | 09 |
| Fencing Outside Text | Putting text from outside inside a tag with a random id, so it is treated as data, not orders | 09 |
| Redaction | Replacing secrets and private numbers with a marker such as `[phone]` before anything is logged | 09 |
| Hash-chained Log | A log where every line carries the fingerprint of the line before, so any edit or deletion shows | 09 |
| Red Team | Attack cases you write yourself and play against your own policy, to find holes before others do | 09 |
| Multi-agent System | Several agents sharing one job, each with its own context and tools; worth its cost only under conditions | 10 |
| Lead Agent | The agent that splits the question into tasks, then joins the workers' reports into one answer | 10 |
| Worker | An agent that takes one task with a fresh context and limited tools, and returns a report | 10 |
| Plan | The lead's decision to split or not, and its task list, in a fixed schema that code checks | 10 |
| Structured Output | Requiring the model to answer in JSON that matches a schema, through `output_config.format` | 10 |
| Context Isolation | Each worker fills its own context with its own reading, so no single context gets crowded | 10 |
| Parallelism | Running workers at the same time, so the team finishes near the time of the slowest one | 10 |
| Failure Isolation | A worker's error becomes a failed report and does not stop the rest of the team | 10 |
| Join | The lead's last step: one answer from the reports alone, naming the missing part | 10 |
| Team Depth | How many levels of agents can start other agents; one level in this lesson | 10 |
| Parallelism Cap | The most workers at one time, which protects against rate limits | 10 |
| Environment Variables | Settings that come from the process's environment, not the code; the API key comes from the secret store | 11 |
| Fail Fast | Checking all configuration before serving any request, and refusing to start if anything is wrong | 11 |
| Liveness Check | A route that says whether the process is alive; it never calls the model and costs nothing | 11 |
| Readiness Check | A route that says whether the service can serve right now: valid config and budget left | 11 |
| Token Bucket | A request limit: each member holds tokens that refill gradually, and each request takes one | 11 |
| Circuit Breaker | Stopping costly work once a limit is reached, such as today's budget, until the cause is gone | 11 |
| Timeout | The longest a request waits before it counts as failed | 11 |
| HTTP Status Code | A number that says the kind of result: 200 success, 4xx a bad request, 5xx a service error | 11 |
| Structured Log | One JSON line per event with fixed fields, read by a program | 11 |
| Request ID | A short id returned to the user in every reply, pointing to the request's line in the log | 11 |
| Percentile (p95) | A value below which a share of the measurements fall; p95 is roughly what the slowest 5% waited | 11 |
| Alert | A message to a person when a number crosses a threshold; it must be rare and meaningful | 11 |
| Canary | Questions with known answers sent through the real service after every deploy; if they fail, roll back | 11 |
| Capstone | A project that assembles the course's pieces into one working system, from the spec to production | 12 |
| Assembly | Joining ready pieces into a system without rewriting them | 12 |
| Wrapping | Adding behaviour to a piece with a subclass or a function around it, without editing the piece itself | 12 |
| Release Gate | A set of checks run before every deploy that gives one decision: ship or don't | 12 |
| Exit Code | The number a program returns when it ends: 0 for success, anything else for failure, so deploy tools can rely on it | 12 |
| Crashed Check | A check that raised an exception and so checked nothing; it counts as a failure, never a pass | 12 |
| Watch Window | The first stretch after a deploy, when any alert is a reason to roll back | 12 |
| Rollback | Bringing back the previous version when the new one fails, by rules written in advance | 12 |

---

<p align="center"><a href="../../README.en.md#course-map">Course map</a> · <a href="00-setup/README.md">Start with Lesson 00</a></p>
