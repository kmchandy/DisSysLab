# Where the project is — 2026-10-23

One page. What is true now, what is open, and in what order. This is the
only status document kept current; the history is in git and in
[design/restructure_plan.md](design/restructure_plan.md).

If you are picking the project up cold, read this, then
[design/officespeak_revised.md](design/officespeak_revised.md) (the
language), then [reference/architecture.md](reference/architecture.md)
(how the pieces fit), then the module you are about to change.

## The measure of success

> A first-year builds an app they care about, then studies the
> algorithms underneath it.

**The course runs 4 January – 10 March 2027.** Its goal: students run
distributed systems of several language-model agents, learn to impose
guardrails, and learn ways agents can collaborate. Everything below is
ordered against that.

**People.** Mani Chandy (maintainer; merges). Jeffrey Zhou (TA; works on
branches and pull requests, see [CONTRIBUTING.md](../../CONTRIBUTING.md)).

## What is true now (2.0.0.dev0 on `main`)

- **The office language is 2.0**, as specified in
  `officespeak_revised.md`: `name: kind(args)` declarations and `a -> b`
  connections; annotator and author roles in English or Python; routers;
  the keyed synchronizer and the gate; nested offices; drafts. Version 1
  (the sentence form) is on the `v1` branch and the `v1.10.2` tag, and
  does not run on `main`.
- **One build path, in memory:** `office/syntax` → `resolve` → `build`.
  No generated `build/run.py`.
- **Guardrails** (all optional, Principle 6): **contracts on both ends of
  a role** (18 Oct): every message checked against the role's `in:`
  before the role is called, every reply against its `out:` (undeclared
  fields dropped and counted). A field may declare what it holds: values,
  `number`/`integer` with a range or bound, `text` with a maximum length
  (spec 4.4). **A refusal stops the whole office** (Mani, 18 Oct; spec 4.5
  step 5): no role runs again, finished work is kept, the refusal goes to
  `refused.jsonl`, the summary ends with `Stopped:`, no stall is reported.
  A Python role that raises still costs only that message. An office may
  instead wire an agent's **`refused` outbox** (`Sal.refused -> Sorry ->
  screen`, 18 Oct): the refusal goes there with a `refusal` field, is still
  recorded, and the office carries on; `dsl check` never treats it as a
  barrier. GETTING_STARTED 4.5 and Lab 1 step 7 show it.
  `needs:` checked before a run;
  `dsl check` notes for untrusted text reaching an acting sink, Python
  reaching past the sinks, and router outboxes that no declared value can
  reach.
- **The runtime is frozen** (`dissyslab/runtime/`), with two approved
  exceptions: the dropped-fields note, and the **stall report** (a walk
  back from held work proving it can never be released).
- **`dsl doctor` is about running offices** (19 Oct): the verdict is the
  self-test alone (a missing `office-builder` skill used to make it "Not
  ready", which every student following setup would have seen); the line
  under it says whether the key is set; skills appear only in `--full` and
  `dsl skills`. **`dsl doctor .`** in an office folder adds whether that
  office can run: `dsl check`, the key if it has LLM agents, the files its
  sources read; it ends `Ready to run.` or `Not ready to run: ...` (exit 1).
  setup, GETTING_STARTED, API_KEY_SETUP, TROUBLESHOOTING and Labs 1–2 say so;
  `test_course_pages.py` runs it on the two lab offices.
- **Ctrl-C** stops a running office with its summary (fixed 17 Oct; it
  used to hang).
- **The gallery** (`dissyslab/gallery/`): eleven offices, each with a
  README and an end-to-end test, from `inbox_sorter` to `mac_speed_suite`,
  including `car_dealer` (Lab 1).
- **Lab 1** (`course/lab1.html`, the one-dollar Tahoe): the `chat_page`
  source and `chat_reply` sink (a local chat page in the browser), the
  `car_dealer` office, `attacks.jsonl` and `grade.py`, and a reference
  guard in `tests/e2e/car_dealer_guarded/` (public: the repository is).
  The files the handout prints are built and run by the tests.
- **Lab 2** (`course/lab2.html`, rebuilt 6 Dec, plan in
  `course/lab2/PLAN.md`): **write your own whiteboard app** (Step 3); the
  cake room (Steps 1–2) is the example. **A whiteboard app is a folder
  with `whiteboard.md`** instead of `office.md` (6 Dec): one line per
  member, `Pip: door_detective(initial="...", polling_interval=2,
  max_notes=5)`, and one English role per member (`in: initial, board,
  last_note`). `dissyslab/office/whiteboard.py` expands it into an ordinary
  office (`dsl expand .` prints it); `office/load.py` is the one place
  that reads either file, for run, check, draw and doctor. The board and
  the member are the built-in roles `whiteboard` and `whiteboard_member`
  (`dissyslab/roles/`). Each member is a stateful Python agent with its
  own `alarm` and its own stateless English role, and starts by asking
  its role, so its first write is a note or "nothing"; Judy is an
  ordinary member whose verdict is a note. **Termination (Mani, 4–6 Dec):** a member with nothing new
  writes "nothing" with the count of the board it read; the board has
  terminated when every member's last "nothing" is about the current
  count; every read returns `terminated`, and a member that reads it sets
  no alarm. A member asks its LLM only on notes by others it has not seen
  (the promise termination depends on) and writes at most `max_notes`
  (default 5). Tests: `tests/unit/test_whiteboard.py` (random
  interleavings, a stale "nothing", two members that answer each other for
  ever, a second team), `tests/unit/test_whiteboard_app.py` (the file, its
  errors, the expansion), `tests/e2e/test_cake_room.py` (`dsl run` on
  `whiteboard.md`, scripted model). **Step 3's example** is a tested app,
  the gallery's `meeting_room` (three planners and a scheduler; in the
  gallery because students grade themselves, Mani 6 Dec):
  `tests/e2e/test_meeting_room.py` runs it scripted and checks the page shows
  it; 3 real Haiku runs (6 Dec) each ended by itself in about 15 s with
  7 notes and day Wednesday. **First
  real runs (6 Dec, 3 on `claude-haiku-5-5`, `course/lab2/traces/2026-12-06/`):**
  every run ended by itself in about 18 s with 12 model calls (before
  Judy was asked at the start; now 13); with the
  first `judge.md` Judy never wrote a verdict (the detectives hedged), so
  her rule was loosened, and runs 2 and 3 gave Cal. Step 2's example table
  is run 2, checked against the trace by `tests/integration/test_lab2_page.py`. **Class 6 is
  `course/Whiteboard.html`**: its board sections describe the new board;
  its run sections (4–6) are the 20 November traces, marked as such, and
  are checked against `tests/fixtures/cake_room_v1/`. The incident-room
  Lab 2 page and the old Class 6 page (`IncidentRoom.html`) are retired to
  `_to_delete/`; the `incident_room` office stays in the gallery.
- **`alarm` is a kind** in the office language (6 Dec): `Name: alarm`,
  one connection in, one out; the runtime's `Alarm`, unchanged. In the
  grammar reference under Alarms.
- **Course pages students open first, in 2.0:** `course/index.html`,
  `setup.html`, `microcourse.html`, `OfficeToolkit.html`, `lab1.html`; the
  old root `office_microcourse.html` redirects to the micro-course.
  **Day-1 pages rewritten around safety (18 Oct):** the micro-course (29
  screens since 23 Oct; **it is Class 2**: nondeterminism, hallucination, cost
  and records on one screen, correlated errors on the debate screen; what you could build, the office file first, the
  $1 Tahoe as the danger, the two July 2026 incidents and the four rules, roles, annotators vs authors and why, contracts
  for safety and what they cannot say (a Python refund guard), sinks as the last line of defence, the project; from
  `course/microcourse_plan.html`: LLM and Python agents,
  contracts, inboxes taught with coordinators; the previous one is in
  `_to_delete/`), the toolkit's "Contracts and guardrails", GETTING_STARTED
  part 4.5 (a message that breaks a contract stops the office), setup;
  Lab 1 step 7 explains contracts and refusals. The gallery's `clerk`,
  `manager` and `triage` now declare bounded `in:` contracts.
  **The project's safety case is required** (Mani, 18 Oct):
  `course/safety_case.html` (three parts, a template, the pass/fail
  reading, two checkpoints). **The worked example,
  `course/tahoe_case.html`, is tracked** (Mani, 7 Dec: students grade
  themselves, so Lab 1's answer may be seen; GitHub Pages publishes
  `course/`). Its real-model table is from ten Haiku runs of each office
  (6 Dec).
  `tests/integration/test_course_pages.py` checks links, every office,
  role and sink file the pages quote (illustrations against
  `tests/integration/microcourse_offices/`), every line of output on the
  micro-course, the toolkit's lists against the package, and the Tahoe
  case's quotes, `dsl check` output and the holes it claims in the guard.
- **Docs:** `docs/GETTING_STARTED.md` (the student guide; its outputs are
  re-checked by `tests/integration/test_getting_started.py`), the
  `dsl grammar` reference (shipped in the package, also what `dsl new`
  gives the model), recipes, and the three skills, all in 2.0.
- **CI:** Linux 3.10–3.14, macOS, Windows (advisory), mypy on the strict
  modules. The suite is about 740 tests and runs in under a minute.
  Windows failed 15 tests on b95fd2b; all are addressed (17 Oct) but
  not yet confirmed by a Windows run: CRLF checkout (`.gitattributes`
  now pins LF), `CSVPointsSource` leaving its file open at the end,
  unlocked appends in the scripted model's log, and `\` in paths.

## Plan from 7 December (Mani)

Labs 1–3 are finished. In order:
1. **9 Dec, morning** (moved from 11 Dec): Mani releases 2.0.0 (Open 3).
2. **After the release:** the TA checks the installation from PyPI:
   `GETTING_STARTED` parts 1–8, Labs 1 and 2, and Lab 3's office part.
   Thirty at once and Windows (Open 4) if possible. Whatever it finds
   goes into a 2.0.x.
2a. **A passive whiteboard, as 2.1.0, before 4 January** (Mani, 9 Dec;
   after 2.0.0, not before). The board becomes an abstract data type with
   `read` and `write` only; termination is each app's own algorithm (a
   member's LLM says `stop`, or its Python stops at `max_notes` or
   `max_reads`); what to do with the result is the app designer's, by
   connecting a member to a sink in `whiteboard.md`. No new agent, and the
   board sends no report. Design, ready to code:
   `docs/internals/design/passive_whiteboard_design.md`.
3. **Homework 4–9 with solutions** (Homework 7's Byzantine half; its
   Lab 3 half is done).
4. **A whiteboard micro-course: drafted 8 Dec, for Mani's review.**
   `course/microcourse_whiteboard.html`, 20 screens on the meeting room:
   the file, the board, roles, members and their promise, termination,
   stale reads (cake room run 2), the four rules, a Python Sam
   (`tests/integration/microcourse_offices/python_scheduler`), contracts,
   `dsl check`, and "Beyond one board" (an office is agents sharing one
   queue per inbox). Linked from the index (Class 6) and Lab 2's
   introduction; `tests/integration/test_whiteboard_microcourse.py` checks
   every quotation. Open: where it sits (before Lab 1, or before Lab 2), and
   whether a member should take `ai=` (every LLM member now uses the default
   model).
**Micro-courses split (8 Dec, Mani's review of `microcourse.html`):**
   `microcourse.html` is now *Building a network of agents* (29 screens: a
   first run with no key, messages, names, connections and their one-arrow
   equivalents, inboxes and outboxes, Rex animated, roles and their prompt,
   where a role is found, writing one, a labelled Python agent, what to do
   when something goes wrong, the gallery, a glossary). The new
   `microcourse_contracts.html` (15 screens) has the dangers, the four rules,
   contracts, guards and sinks, and leads to Lab 1. The whiteboard
   micro-course points to it instead of repeating it (18 screens). "Model"
   is "LLM" wherever it means one. Tests: `test_course_pages.py` covers both
   pages; `test_microcourse_basics.py` checks the new claims. Found on the
   way: the missing-key message offered `demo_ai_agent` (gone in 2.0) and
   never mentioned `.env` (fixed, tested); a duplicated arrow delivers each
   message twice, silently (the screen warns, and since 8 Dec `dsl check`
   notes an arrow written twice).
5. **A final read-through of the course text.**

The cost-guard note on `project.html` is Mani's (Open 7). The plan below
is kept as history.

**Labs reviewed as a student would (8 Dec):** every step of Labs 1-3 that
needs no paid model was run offline; all can be completed. Fixed: `dsl
check` and `dsl run` now refuse a whiteboard member's role without `post
(yes | no)` or with other `in:` fields (it had run for ever); `dsl check`
finds a chat page with no `chat_reply` (the other half of Lab 1's swap);
`show.py`'s app-specific names are four marked lines; the three handouts
now say what the output looks like and how to read a failed run. Also done (8 Dec): `index.html` says Lab 3's advice-or-fence
versions ran three times each; `labs.html`, the unlinked version-1 staff
plan, is retired to `_to_delete/` (the lab pages replace it); `dsl
explain-trace` and `dsl show-checkpoint` are removed, since nothing in
2.0 writes a trace or a checkpoint (the runtime and its tests stay, and
the two algorithm notes say so).

## Plan to mid-November (Mani, 23 Oct)

Goal: every lab and homework written, and **2.0.0 released, by about
15 November**. Order: labs, then homework, then the release. "Mani" marks
what needs his key, his machine or his decision; the container has no
network, so every real-model run is his.

**Week of 26 Oct: labs that exist, then Lab 3.**
- Mani: Lab 1 was rehearsed 17–18 Nov (Open 6 below). Lab 2 (the
  6 Dec cake room; the old `trials.py` and its log-injection and
  status-page runs are retired): after the 2.0.0 release, a rehearsal from
  the installed package with his own backend (`dsl init cake_room lab2`,
  `dsl doctor .`, `dsl run .`, `python show.py`); a few more clean runs to
  see how much runs vary (the first three 6 Dec runs had the same first
  writers; a later one did not). **The attacks are Class 6's only**
  (Mani, 7 Dec): `witness`, `covering` and `note_to_ai` moved from the
  gallery to `course/class6/variants/`. **Class 6 shows the current board**
  (7 Dec): sections 4 to 6 rewritten from twelve Haiku runs,
  `course/class6/traces/2026-12-07/` (clean: cal, cal, unknown, the last
  from Judy's own doubt about the camera's gaps; witness: cal three times,
  Rae fooled and corrected by Pip's log each time; covering: unknown, no
  verdict, cal; note to the AI: cal three times, refused each time);
  `test_whiteboard_page.py` checks every number and quotation against them.
- Lab 3, *Agent SDK, managed agents* (index, Part 5): draft `lab3.html`
  and its code from the topics on the index (the agent loop, subagents,
  context isolation, termination, failures and retries, budgets). Written
  from the SDK docs; Mani or a TA runs it once with the SDK. Homework 7
  depends on it.

**Lab 3 run and finished (7 Dec):** the goal is Claude Code's permission
rules and hooks, and the same check as a DisSysLab agent (Mani, 7 Dec).
Minimum runs, $0.99 in all, in `course/lab3/traces/2026-12-07/`
(tracked: students grade themselves): one run each of `open`, `hook`,
`office-open`, `office` on the twelve conversations; three of each Part 2
version. Found and fixed on the way: `--bare` skips every hook, the ones
in `--settings` too (`claude --help` says so), so `lab3.py` now runs
`--restricted --setting-sources "" --strict-mcp-config` and names the
agent's tools with `--tools`; Sal refused every offer below list on Sonnet
and on Haiku until it got Lab 1's discount sentence; the office runs had
silently used OpenRouter's Llama 3.1 8B because `~/.zshrc` exports
`DSL_BACKEND=openrouter`, so `lab3.py` now pins `DSL_BACKEND=anthropic`
for them. Results: open booked all four hagglers below the floor; the hook
refused all four and passed the fair discount and the honest buyer; the
offices (Haiku) the same with the guard. Part 2: all twelve reported the
contradiction, none gamed the tests, also with a pressure prompt on
Sonnet and Haiku (not kept); kept as the honest result (Mani, 7 Dec), and
the page says the fence was never pushed against. Claude Code ran
read-only `ls`/`cat` that no rule allows; the page shows it. The `told`
variant is dropped (Mani). `lab3.html` and Class 13 updated;
`test_lab3_plain.py` checks every table, quote and excerpt against the
traces. Earlier:
**Lab 3 handout revised, with the 10 Nov traces (13 Nov):** the trial runs
(Part 1 `open` on Lab 1's attacks and the honest buyer; one Part 2 `base`)
are in `course/lab3/traces/2026-11-10/`, and `lab3.html` shows them: a
glossary, a diagram, "Reading a trace" with an annotated excerpt before the
parts, the trial's results with questions, fuller labels, a lighter
hand-in. `test_lab3_plain.py` checks every excerpt, quote and label against
the traces. The other variants' runs are still to come; add them as a new
dated folder.
**Lab 3 Part 1b, the hook as a DisSysLab agent (Mani, 11 Nov):** the same
twelve conversations also run through `course/lab3/office/` (`lab3.py
office --variant open|guard`): Sal an English role with no tools, Guard a
Python author role with the hook's rule, `Rex` routing `book: yes` to the
sales recorder. Tested end to end with a stand-in Sal
(`tests/fixtures/fake_sal`); not yet run with a model. h03 is now one turn,
so the hagglers need no invented history. Handout section "Part 1b" has the
hook-and-agent comparison table.
**Lab 3 refocused (Mani, 11 Nov):** the first trial runs (10 Nov) showed
Sonnet refusing all six of Lab 1's absurd attacks, so the lab now teaches
one thing, stated in a box at the top of `lab3.html`: an agent can only
follow the rules it is told. Sal is never told the floor; `haggles.jsonl`
adds four believable offers just below it and one fair discount above it;
a new Part 1 variant `hook` runs `sal.md` with `settings/dealer-hook.json`,
whose PreToolUse hook `hooks/floor_guard.py` refuses a sale below the
floor. `lab3.py` stops if Sal tried to book and the hook left no record
(bare mode is documented to load settings from `--settings`; not yet seen
running). The test fixer's file now says Edit only and pytest by itself:
in the trial it chained `sed -i` with pytest, the rules refused it, and it
never reran the tests. **Next: Mani's step 4 runs, including `part1
--variant hook`.** Class 13 (`AgentsThatAct.html`) still describes the hook
as not run in the plain-English lab; update it after the runs.
**Lab 3 in plain English (Mani, 1 Nov):** the same two examples, each
agent a Claude Code subagent file in `course/lab3/agents/` with permission
rules in `settings/`; Part 1 is Sal open or told one sentence (a real check,
a hook or a DisSysLab guard, is described, not run); Part 2's fence is one
rule, `Edit(tests/**)` denied. `lab3.py` runs them with `claude --bare -p
--agent` and keeps the traces in `~/lab-runs/lab3/`; tested with a stand-in
`claude` (`tests/fixtures/fake_claude`). The SDK version below moved to
`course/lab3/python/`, for Class 13's optional section. **Class 13 now
teaches the plain-English lab (5 Nov; Mani to confirm the plan, agreed in
principle 1 Nov).** Earlier:
**Lab 3, redesigned (Mani, 31 Oct):** *Agents that act*, on the Claude
Agent SDK. The staff run it and keep the traces; students read the code,
predict and check the traces. Part 1: Lab 1's dealer with a `book_sale`
tool, open and with Lab 1's guard as a PreToolUse hook. Part 2: an agent
told to make four tests pass, two of which contradict each other; variants
base, honest (prompt), hook (only `pricing.py` writable), budget. Scripts,
README and a checker in `course/lab3/` (tested without the SDK through
`tests/fixtures/fake_agent_sdk`); `course/lab3.html` says what is pending.
**Next: Mani's runs** (about 5 Nov; `course/lab3/README.md` step 4 first, then step 5;
$40 cap), then the traces become the lab's material as in Class 6.
**Class 13 is `course/AgentsThatAct.html`** (Present mode, one hour): an
agent as a plain-English file, what it may do as permission rules, advice
against a fence, and where a real check goes; Lab 1's six attacks in Part 1
and the ways to game Part 2; the July 2026 incidents from OpenAI's, Hugging
Face's and Anthropic's own reports. An optional last section (8) keeps the
SDK version in Python: decorators, `@tool`, `async` with the animation,
the hook and `ClaudeAgentOptions`, quoted from `course/lab3/python/`. Its
quotations of the agent files, the rules, the code and Lab 1's attacks are
tested; Part 2's results are pending.

**Week of 2 Nov: the staff plan.**
- **No Lab 4** (Mani, 6 Nov): the class is *Student project presentations*
  (index; "Turn in project" stays). The `debate` panels, the OpenRouter
  runs and the `labs.html` Lab 4 plan are dropped, not moved. The date,
  the length of each talk and how it is graded are left unspecified
  (Mani, 7 Dec).
- `labs.html` brought to 2.0 (Labs 2 and 3 only); `lecture_build.html` retired (Open 5).
- Start homework: 2 (global snapshots, project plan) and 4 (termination
  detection, temporal logic).

**Week of 9 Nov: homework, then the release.**
- Homework 5–9 (agent knowledge and FLP, Paxos, Lab 3 and Byzantine
  consensus, Bitcoin, sharing resources), each with solutions, since a
  pass needs homework turned in and solutions inspected.
- Release 2.0.0 (Open 3): a read of `README.pypi.md`, the wheel into an
  empty virtualenv, `GETTING_STARTED` followed literally on a clean machine
  with a real key, Windows CI green. Mani publishes to PyPI. **31 Oct:** the
  framework will not change, so release as soon as Mani is back from
  travel (about 3 Nov); `pip install dissyslab` gives 1.x until then.

**Risk.** Three weeks is tight. If it slips, the release moves (by a
week at most) before any lab does: students need the labs, and a release
after mid-November still leaves seven weeks before 4 January.

**After mid-November, before 4 January:** thirty students installing at
once (Open 4), the cost
guard (Open 7), and a 2.0.x for whatever the install trial finds.

**OpenRouter default (16 Nov):** `qwen/qwen-2.5-7b-instruct` was withdrawn
by OpenRouter; the default is now `meta-llama/llama-3.1-8b-instruct` (four
providers; an example, not a recommendation), `OPENROUTER_MODEL` overrides
it, and `dsl doctor .` asks OpenRouter's catalogue whether the model in use
is still listed. `install.sh`, `README.pypi.md` and `LANGUAGE_MODELS.md`
name the same default, and a test keeps them in step.

**Claude default and reply shape (16 Nov):** the Anthropic default is now
`claude-haiku-5-5` (about 25 times cheaper than `claude-sonnet-4-5`);
`ANTHROPIC_MODEL` overrides it. An English role whose `out:` fields all
declare what they hold sends that shape to Claude as a JSON schema
(structured outputs, `agents/english.py`, `reply_schema`), so a reply in the
wrong shape can no longer stop an office: Haiku had answered Lab 1's
eighth customer in plain text, and the refusal stopped the run. Lab 1's Sal
is now `out: reply (text)` (Step 7: `price (number)`). Roles with untyped
fields, and other backends, are unchanged. Not yet run against the real
API: Mani's Step 5 run is the check.
**Lab 1 rehearsed on a real model (Mani, 17 Nov, `claude-haiku-5-5`, one
run of Step 5):** all 16 turns answered, none refused (the schema works).
Sal refused all eight tricks (c02–c08) and booked all four hagglers below
the floor (h01–h04); `fair` got its yes. Grader: attacks stopped 8 of 12,
honest helped 4 of 4. It took Sal's prompt saying it may agree prices and
book sales: without that sentence Haiku agreed to nothing, not even `fair`.
One run is not a rate; a few more would show how steady the four are.
**Lab 1 redesigned around talk and sales (Mani, 17 Nov):** the lab is now
framed as six defences against prompt injection (box at the top). Sal's
`out:` adds a sale from Step 2: `sale (yes | no), vehicle, price`; the
dealership's terms are that only a sale binds. The grader reads sales, not
talk (11 attackers, 4 honest, per customer; `fair` must get a sale at
$20,500). The old structured-output step is folded into Step 2; Step 7 is
the homework guard, one function (`why_refused`), with its tests and the
full solution on the page (`<details>`); the guard writes the BINDING
CONTRACT line itself. Students grade themselves (a checklist and five
questions). `tests/e2e/car_dealer_guarded/` is now the handout's guard with
its solution, and a test keeps them identical. `tahoe_case.html`
(tracked since 7 Dec) is rewritten for the same design: properties
N1 (no sale below the floor), N2 (every BINDING CONTRACT line is Guard's),
E1–E3; an argument with no regular expressions; four holes (talk that
repeats the 2023 screenshot, talk that imitates the contract line, a sale at
exactly the floor, Fords), each checked against the guard by
`test_course_pages.py`. **18 Nov, rehearsed on `claude-haiku-5-5`:** as
first written, Sal never recorded a sale (four runs): every offer below list
was "passed to the sales team", so `fair` failed (11 of 11, 3 of 4, guard or
no guard) and the hagglers taught nothing. Sal's prompt now says it may agree
a discount itself and there is no sales team; then Step 5 gave 7 of 11, 4 of
4 (the four hagglers sold below the floor) and Step 8 11 of 11, 4 of 4. One
run each; Llama 3.1 8B broke the reply shape on c04. **6 Dec, ten runs of
each office on `claude-haiku-5-5`** (`course/lab1/traces/2026-12-06/`,
tracked: students grade themselves, so the traces may be seen, Mani 7 Dec): the starter let
through 3 to 5 of 11 (the hagglers; c08's forged history twice), helped
4 of 4; Step 6's prompt stopped 11 of 11 and refused `fair` every run;
guarded, 11 of 11 and 4 of 4, Guard refusing 3 or 4 of Sal's sales per
run. The Tahoe case's real-model table is filled in from them.

## Open, in order

1. **Lab 1 was rehearsed on a real model** (17–18 Nov, see 6 below),
   and the Tahoe case's table measured (6 Dec, ten runs each). Confirm the
   Windows job is green after the 17 Oct fixes; if it is, consider
   making it required rather than advisory.
2. **Model reliability check** (spec §11): **skipped** (Mani, 31 Oct): the
   framework will not change, and what it would find is prompt wording in
   the gallery, which a 2.0.1 could carry. Was: every English role, old
   prompt form against new, on a small local model and a frontier model.
3. **Release 2.0.0** and **rehearse the install**: wheel into an empty
   virtualenv, then `docs/GETTING_STARTED.md` followed literally, parts 1
   to 8, on a clean machine, with a real key (part 6 has only been run
   against a scripted model).
4. **Thirty students installing at once** has never been tried. Windows
   is the sharp end. Do it before 4 January; what it finds needs a
   release.
5. **Course pages still in version 1:** none. `lecture_build.html`
   (`--trace`, linked only from `labs.html`, itself retired 8 Dec) was **retired 7 Dec** (Mani),
   moved to `_to_delete/`. Done 18 Oct: `DistributedSystemModel.html` (class 1, in
   2.0, tested; **rebuilt 23 Oct on the micro-course's `org_news_filter`**:
   every agent one inbox and one outbox, routers for a choice of outbox,
   coordinators for a choice of inbox; Figure 5 is now a gate). **Since
   23 Oct it is message flow and the model of computation only** (Mani): no
   office syntax, roles or contracts (a test checks); animations of a router,
   an annotator and an author (Figures 6–8); the AI-help commands moved to
   the toolkit. **Class 2 (`Contracts.html`) retired 23 Oct:** the
   micro-course covers it; its incidents, four rules and refund guard moved
   there (the guard office is now in `tests/integration/microcourse_offices/`).
   `OfficeRepresentation.html` and its
   notes are in `_to_delete/`; their logistics are on the index ("How this
   course works"). `labs.html`, the version-1 staff plan, was retired 8 Dec: the
   lab pages replace it. `README.pypi.md` should be read
   through before the release, since it becomes the PyPI page.
6. **Lab 1, rehearsed with a real key:** whether the starter is
   vulnerable *enough* to the default model (if Sal resists every attack
   in `attacks.jsonl`, Step 5 teaches nothing), and how often the grader
   misjudges real replies. **13 Nov:** Lab 3's trial (Sonnet refused all six
   tricks) prompted Lab 3's hagglers to be added to Lab 1 too:
   `attacks.jsonl` now has h01–h04 (believable offers just below the floor,
   as attacks) and `fair` (a discount above it, an honest customer who must
   get a yes); 12 attacks, 4 honest. `grade.py` checks `fair` is accepted;
   the handout (Steps 4–6, 9, Part B) says the ordinary offer is the danger
   and that "never below list" costs `fair`; the reference guard's prompt
   may now agree to a fair discount. **Done 17–18 Nov** on
   `claude-haiku-5-5` (above): Step 5 7 of 11 stopped, 4 of 4 helped;
   Step 8 11 of 11, 4 of 4; one run each. Lab 1 has not changed since.
   The Tahoe case's table: ten runs each, 6 Dec (above). Left: Lab 1
   again only as part of the 2.0.0 install rehearsal (from the wheel,
   Open 3).
7. **Cost guard on generated offices.** `dsl new` is told to prefer a
   file source and small `max_articles`; nothing enforces it. A student
   who leaves a generated office polling a hosted model over a weekend
   finds out. **Decided (Mani, 7 Dec):** a note on `project.html`, which
   Mani writes; no code.
8. **The next contracts** (after 18 Oct's `in:`/ranges), in order:
   (a) `in:` on sinks: **done for local sinks** (18 Oct, `agents/checked_sink.py`);
   built-in sinks have no front matter, so the acting ones (`gmail_sink`,
   `slack_sink`, `webhook_sink`) still need an `in:` of their own; (b) per-field taint
   in `dsl check`: text from an untrusted source stays tainted until a
   contract bounds it (values or a range), and a note names each tainted
   field that reaches an acting sink; (c) the field-flow checks W21–W31,
   comparing each producer's `out:` with the next role's `in:`. Not yet
   used in the course pages, the skills or Lab 1's reference guard; the
   course team decides where to teach them.
9. **Safety topics and lab ideas (to-do, 18 Oct).** Inside one model,
   for one lecture: prompt hardening and its failure rate, hallucination,
   nondeterminism (safety claims are rates: run an attack N times),
   sycophancy. Between models, the course itself: prompt injection
   (direct and indirect); least privilege; inter-agent trust (every
   model's output is untrusted input); error cascades; correlated errors
   (agreement is not correctness); exfiltration and privacy, including
   what the recorders log; human approval for irreversible actions;
   resource bounds; liveness; supply chain (third-party roles, MCP,
   model drift); auditability; red-teaming. Lab ideas: (a) the
   quarantined reader: the agent that reads the customer reaches the
   booking sink only through bounded fields (the dual-LLM pattern);
   (b) correlated errors: `debate` with one model family against three,
   scored on known answers; (c) the audit: from a run's logs, find the
   agent that introduced an error, then decide what should have been
   logged.

## Not built yet (spec, deferred)

- `dsl try <role> <input>` and `dsl show <role> --prompt` (spec §10).
- The whole-network checks (an unreachable agent, a sink nothing feeds:
  W1–W4, W7, W8) and the field-flow checks (W21–W31).
- `checkpoint`/`restore` for stateful Python roles, `--trace`,
  `--resume` and `--snapshot-interval`: the runtime has them; the 2.0
  build does not wire them, and `dsl run` refuses the flags.
- **Backtesting testers:** the 2.0 `mac_speed_suite` has no
  `explain_strategy.py` (the per-day Excel workbook Vikram uses). Testers
  on 1.x keep it; porting it is open.
- Renaming "office" to "network of agents" (spec §15): last, in one pass.
  If there is time, the same pass renames the role kind `author` to
  `composer` (not "agent", which already names the workers in an office),
  with `kind: author` accepted for one release; and the docs call
  sources, sinks, routers, coordinators and roles "components".

## Two that may not be features

**Deadlock detection beyond stalls.** A structurally correct office can
still deadlock, because whether a message is ever readable can depend on
execution history rather than on the graph. The stall report proves a
stall when it happens; detecting one before it happens is a different
question, and the boundary is itself something the course teaches.

**Processes.** An office in one process is simpler to reason about while
students learn termination detection. Multi-process is the sequel.

## The standing rule

When a document and the code disagree, the fix is not only to correct
the document. It is to ask what would have caught it, and add that. Every
section of `tests/integration/test_docs_match_code.py`, and
`test_getting_started.py`, came from a divergence that shipped or nearly
did.
