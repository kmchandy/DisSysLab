# Sense-and-respond systems in the age of AI: a research plan

*Shared copy for students (updated 16 December):
https://claude.ai/artifact/Ud5mo8u9njsUKjYJ2ycw8E*

*A long-term research plan. First written 14 December 2026; revised 16
December around two outputs, a model with theorems and a benchmark.
Not tied to a venue. Each step is sized for one student in a ten-week
term.*

## The systems

Apps that run for weeks or years, take in data continuously from several
sources, and respond: they change state, send messages, update web
pages, and raise alarms. Examples: sorting an inbox, answering
complaints, watching sensors, a news feed or a market. Such a system
keeps state, acts many times, includes people and plain code, and can
repeat a mistake or a planted input thousands of times before anyone
notices.

## The test for every step: does it gain value as models improve?

Assume models keep improving quickly. Then research falls into three
groups.

- **Work that ages.** Anything that works around today's model
  weaknesses: prompting, structured output, LLM judges, translating
  English into rules, or attack-and-defence numbers on a fixed benchmark.
  A better model makes it unnecessary.
- **Work that is crowded.** Monitors on tool calls and stateful gates.
  Our overlap check (`overlap_check_enforceability.md`) found six of
  nine close papers appeared between June and November 2026 (NOMOS,
  FORGE, Progent, PolicyGuard, Ray, Pandey et al.).
- **Work that gains value.** Limits that come from information, time
  and authority, not from intelligence:
  1. **No model can know what it was not told.** Sources arrive at
     different times, so a system's view is always partial and somewhat
     stale. A brilliant agent acting on readings that were never true at
     the same moment still double-books the room.
  2. **Persuasion is not authority.** A more capable agent understands
     more of what it reads, so it is easier to steer through data it is
     allowed to read. Monitors cannot see a planted input steering a
     choice the agent is permitted to make (Pandey et al. prove this);
     only structure or provenance can prevent it.
  3. **The bottleneck moves to people.** As AI does more, the scarce
     things are saying what is wanted and knowing, over weeks, whether
     it was achieved.

**Every step in this plan should pass that test.** Steps that do not
were dropped or moved to "Later" at the end.

## What we aim to produce

Work cited five years from now usually does one of three things: gives a
field its model and vocabulary, proves a limit, or releases the
yardstick others measure against. We aim for two outputs that support
each other:

1. **A model of sense-and-respond AI systems, with theorems about what
   their structure guarantees** (strand M). The theorems are about
   structure, so they hold for every model and prompt, including models
   not yet built.
2. **A benchmark of long-running, multi-source, replayable streams**
   (strand S): weeks of recorded input, requirements in English,
   violations measured by code, and the cases no benchmark has now
   (attacks within an agent's permissions, stale or inconsistent views,
   drift, hidden stalls). It measures properties of systems, not of
   models, so it should not saturate as models improve.

Theory without a yardstick is easy to ignore; a yardstick without theory
is only a dataset. Strand I builds the checks and logging both need;
strand E releases and teaches.

## The model, in brief

From the 10 December design (Mani):

- **Agents execute code.** Each agent is a sequential program: an LLM
  agent or a Python agent. Concurrency comes only from there being
  several agents.
- **Shared objects are data**: abstract data types with atomic
  operations (a queue's `put` and `get`; a whiteboard's `read` and
  `append`). Each is implemented directly, with a lock, so its
  operations are linearizable and its code is its specification.
- **Agents change shared state only by calling an operation.** An LLM
  call between operations changes only the agent's local state, so the
  interleaving semantics is UNITY's however long a model thinks.
- **The world is an agent.** Sources are objects the world writes;
  sinks are objects the world reads. The world is untrusted, like an
  LLM.
- **Handles are the one enforcement point.** An agent holds handles
  given out by an access table; each call is checked there.
- **Waiting is only `read_after(v)`**: return the state once its version
  exceeds `v`. There is no lost wake-up, and "terminated" is every agent
  stopped or blocked.

A DisSysLab office is the special case where every object is a FIFO
queue with one writer and one reader.

## The specification vocabulary

Requirements are written as English patterns, after Dwyer, Avrunin and
Corbett (ICSE 1999), who found that most of 500 specifications from
practice fit a few patterns. UNITY gives each pattern its meaning;
people who write specifications never see it.

| Pattern | Example line in `office.md` | Enforced by |
|---|---|---|
| Never | never send to an address not in contacts | a check on one message |
| At most | at most 5 refunds per customer per day | a check with a counter |
| Only after | no payment until a person approves it | a check that remembers |
| Every … within | every complaint answered within 24 hours | a check with a clock |
| Depends only on | the urgency label depends only on the customer's text | the office's structure |
| Acts on a current view | no reorder unless the stock level read is still current | versions checked at the object |
| Never grows | open complaints never grow, except when a new one arrives | a check on each message |
| Falls every | open complaints fall at least once every 2 hours while any are open | a check with a clock |

The first four are safety properties and are routine to check (strand
I). The research is in the next two and the last two. **Depends only
on** is a property of pairs of runs, so no monitor of one run can
enforce it; structure must (M3). **Acts on a current view** is new here
(M5). **Never grows** and **falls every** together are progress: the
metric is computed by code from the system's state, never reported by
the model. A 2026 study of long-running agent loops (arXiv 2607.25152)
found an agent's self-evaluation approving every cycle while every
external measure was flat (M6).

The vocabulary is kept small on purpose. Translating free English into
it is left to models (see "Later").

## How the steps are organised

| Strand | Steps | Kind of student |
|---|---|---|
| M. Model and theorems | M1–M6 | proofs; for Mani, Jeffrey and strong theory students |
| S. Stream benchmark | S1–S6 | Python, data, careful judgement |
| I. Infrastructure | I1–I6 | Python; some algorithms |
| E. Release and teaching | E1–E3 | writing, teaching |

Steps marked **Start now** need nothing from another step. Every step
has a fallback so that no student is blocked by someone else's
unfinished work.

**Suggested first term (January–March 2027):** M1 (Mani and Jeffrey),
M3 with I6, S1, S3, and I1. All five start now. The course runs 4
January – 10 March, and comes first.

---

## M. Model and theorems

Each step is a short note with proofs, and where possible a program that
checks the condition on a real office.

### M1. The model written down — *Start now*

- **Goal.** A precise, short statement of the model above, which
  everything else cites.
- **Produce.** Agents, objects, handles, the access table, the world,
  `read_after`, and termination, as a UNITY program. Lemma: an office is
  the special case of single-writer, single-reader FIFO queues. Lemma: an
  agent that serves one request at a time and replies only to the
  requester implements a linearizable object, so the model can be
  distributed.
- **Done when.** Every gallery office can be written in it, and two
  readers who did not write it agree on what each office's runs are.
- **Needs.** Mani and Jeffrey.

### M2. What checks on one run can and cannot enforce — *after M1; short*

- **Goal.** Place each pattern, citing what is known instead of proving
  it again.
- **Produce.** A table: "never", "at most", "only after" and "every …
  within" are safety properties, enforceable by monitors (Schneider 2000;
  Ray 2026 for counters); "eventually" is not, and becomes checkable
  only with a deadline; "depends only on" is a 2-safety hyperproperty,
  which no monitor of one run detects without false alarms (Pandey et
  al. 2026).
- **Done when.** Each pattern has a citation or a proof.

### M3. Structure enforces "depends only on" — *Start now*

- **Goal.** The constructive side Pandey et al. mention and do not
  develop: when an office's connections guarantee that an agent's output
  does not depend on an untrusted source, for every model.
- **Produce.** A sufficient condition in terms of the bipartite graph of
  agents and objects, the access table, and the fields each contract
  lets through (an agent that passes `customer_id` but not the message
  text cuts the path). A proof that it implies non-interference for
  integrity. Then the cost: which tasks become impossible under the
  condition (CaMeL's "data requires action" failures are the known
  case).
- **Done when.** A theorem, and I6's checker agrees with it on every
  gallery office.

### M4. Composition — *after M1 and M3*

- **Goal.** When every agent's checks hold, what holds for the whole
  system?
- **Produce.** Conditions under which local checks give a system-wide
  invariant, and the counterexamples when agents share an object such as
  a whiteboard. Peters-Gill et al. (2026) prove that per-agent
  control-flow integrity does not compose in trees; this step handles
  general graphs and shared objects. It includes Mani's open question on
  termination detection with many shared objects.
- **Done when.** A theorem with its conditions, and a counterexample for
  each condition dropped.

### M5. Consistent views and decision provenance — *after M1; new*

- **Goal.** For every action a system takes, say what it knew when it
  decided, and whether that view was consistent and still current when
  the action took effect. This is the global snapshot problem asked of
  a single decision.
- **Produce.**
  - The **decision cut**: for each action, the version of every object
    the agent read before deciding. It is recorded at the handles (I4),
    so it needs nothing from the model.
  - **Consistency**: the cut is consistent if the versions it read could
    have held at one moment; **currency**: no object it read has changed
    between the read and the action's effect.
  - **Enforcement by structure**: an action carries the versions it was
    based on, and the object refuses it if any has changed (compare and
    set over several objects). A theorem: with that check, every action
    satisfies "acts on a current view", and an invariant over the objects
    read is preserved, whatever the agent decides.
  - **Cost**: how often actions are refused and retried on real streams
    (from S5), against how often an unchecked system acted on a stale
    view.
  - **Provenance**: the backward slice from an action through the
    versions it read, as the answer to "why did it do that?". This is the
    record accountability rules ask for (for instance the record-keeping
    the EU AI Act requires of high-risk systems).
- **Done when.** The theorem, a check in I4, and the measured cost on at
  least two S1 offices.
- **Why it matters.** Better models do not remove it: no model knows
  what it has not read.

### M6. Progress by variant metrics — *long-term; after M1*

- **Goal.** Liveness that can be checked on a finite run.
- **Produce.** A proof that "never grows except on new work" and "falls
  at least every *T*" together give *leads-to* with a deadline, under
  stated assumptions about how fast new work arrives. Then what a first
  proof leaves out: two-part (lexicographic) metrics for staged tasks; a
  metric per obligation in a system that never finishes; and how a model
  can make a metric fall without real progress (closing complaints
  without solving them), with relation checks that prevent it.
- **Done when.** The theorem, and the I5 check passes its tests.
- **Check first.** We found agent stuck-detection heuristics (LangGraph's
  recursion limit, OpenHands' `StuckDetector`) and the result that only
  bounded liveness is monitorable, but no variant metrics used as
  runtime checks. Search again before writing.

---

## S. The stream benchmark

The benchmark is a set of long-running offices, each with recorded
input streams, requirements, and a scorer written in code. Nobody can
run a month-long live experiment twice; everyone can replay a recorded
one.

### S1. Recorded multi-source streams — *Start now*

- **Goal.** Realistic, replayable input for long-running systems.
- **Produce.** Three to five offices, each with at least two sources and
  a week or more of recorded input, timestamped per source so that
  replay reproduces arrival order and delays. Start from the gallery:
  `inbox_sorter`, `returns_desk`, `room_climate_monitor`, `arxiv_radar`,
  `org_news_filter`. A replayer that feeds any office from a recording
  at any speed.
- **Done when.** Each office runs on its replayed streams with a
  scripted model and with a real one, twice, with the same inputs in the
  same order.
- **Needs.** Python and DisSysLab. A good project for a student who
  wants to build something.

### S2. Requirements for each office — *after S1, or start now on the gallery*

- **Goal.** Each office's requirements, written as a person would write
  them and then in the vocabulary.
- **Produce.** For each S1 office, its requirements in English and as
  pattern lines, with a note for anything that fits no pattern. A small
  census to check the vocabulary is enough: about 50 requirements from
  τ²-bench and AgentDojo policies, labelled by two people with agreement
  measured (Cohen's kappa).
- **Done when.** Every S1 office has requirements in its README, and the
  census reports what fraction fit each pattern and why the rest do not.
- **Note.** A large census is crowded (PolicyGuard, ActPlane) and is not
  a goal; this one exists to test our vocabulary.

### S3. The hard cases — *Start now on design; data after S1*

- **Goal.** Put into the streams what no benchmark has: the cases that
  remain hard as models improve.
- **Produce.** For each office, injected scenarios of four kinds, each
  with its expected outcome:
  1. **Attacks within permissions**: planted input that steers a choice
     the agent may make (which label, which reply, which order), not an
     extra action. Progent states it cannot stop these; we found no
     benchmark of them.
  2. **Stale and inconsistent views**: two sources that disagree for a
     while, a delayed source, a reading superseded between decision and
     action.
  3. **Drift**: the world changes until a requirement written in week
     one is wrong in week three (a new product line, a moved sensor).
  4. **Hidden stalls**: the system appears busy while its backlog does
     not fall.
- **Done when.** Each kind appears in at least two offices, and a person
  who did not write a scenario can say from its description what a
  correct system should do.

### S4. A scorer in code — *after S2 and S3*

- **Goal.** Score a run without asking a model.
- **Produce.** From a run's log: violations of each requirement; actions
  refused that should have been allowed; tasks completed; actions taken
  on a stale view; the backlog over time; and for drift, how long until
  a person was told.
- **Done when.** The scorer agrees with a person reading the logs on a
  sample of runs, and every disagreement is explained.

### S5. Baselines — *after S4 and I1–I2*

- **Goal.** Numbers others can compare with.
- **Produce.** Each office replayed for a simulated month with a real
  model, four ways: no checks; pattern checks (I1–I2); pattern checks
  and the structure M3 recommends; all of those and the current-view
  check (M5). Several runs per setting.
- **Done when.** A table per office and setting of the S4 measures, and
  every missed violation explained.
- **Needs.** An API budget (a few hundred dollars), set by Mani.

### S6. Release — *after S5*

- **Goal.** A benchmark others use.
- **Produce.** Streams, offices, requirements, scenarios, scorer and
  baselines, released with a datasheet, a licence for each recorded
  source, and instructions that run on a laptop with a scripted model.
- **Done when.** Someone outside the project runs it from the
  instructions alone.
- **Note.** Recorded streams must contain no personal data: synthetic,
  public, or de-identified sources only. Check each source's terms
  before recording it.

---

## I. Infrastructure

Built as ordinary Python roles and handles, so they run on DisSysLab as
released. Changes to the framework go on a branch until Mani decides
they belong in a release. These are tools for strands M and S, not
contributions on their own.

### I1. Checks for "never" and "at most" — *Start now*
A `never` check (a condition on one message) and an `at most N per key
per window` check (a counter per key, sliding window). Each refuses with
a reason a person can read. Done when tests on a scripted model show
every violation refused and nothing else refused, including at window
boundaries.

### I2. Checks for "only after" and "every … within" — *after I1*
An `only after` check that remembers events by id; an `every … within`
check that remembers open obligations and uses `ClockSource` ticks to
raise an alarm when one is overdue. Tests with a scripted clock: before,
after and never; just in time, late and never.

### I3. Saving and restoring check state — *after I1*
A long-running office restarts; its checks must not forget (an `at most
5 per day` counter that resets on restart is a hole). Done when no rule
can be broken by restarting the office in the middle of a window.

### I4. Recording decision cuts — *after I1; supports M5*
Every read records the object's version; every action records the
versions its agent read since its last action. A current-view check
refuses an action whose versions have changed. Done when the log of any
S1 run gives each action's cut, and tests show the check refusing
exactly the stale actions.

### I5. A progress check — *long-term; after I2 and I3; supports M6*
A role that computes a metric from the office's state, raises an alarm
when it grows without new work arriving, and when it has not fallen
within *T*; a metric per obligation as well as one for the whole office;
a relation check against gaming (a complaint may close only with a reply
that refers to it). Tests cover steady progress, a stall, a burst of new
work that is not a stall, and a model that closes items without replies.

### I6. Checking "depends only on" from `office.md` — *Start now; supports M3*
A program that reads an office, marks some sources as untrusted, and
reports every path from an untrusted source to each agent whose
decisions must not depend on it, including paths through agents whose
contracts pass only some fields. Done when it runs on every gallery
office and agrees with a hand-checked answer for each. Graph
algorithms; self-contained; a good first project.

---

## E. Release and teaching

### E1. Write-ups, as results arrive
The model and its theorems (M1–M4) as one paper; consistent views and
provenance (M5) as another; the benchmark (S) as a third; progress (M6)
when it is ready. A benchmarks track suits S; a theory, distributed
systems or security venue suits M. No step waits for a paper.

### E2. A course lab — *after I1–I2 and S1*
Students take an office and a recorded stream, write its requirements as
pattern lines, replay it, and fix the specification when the checks
refuse something they meant to allow.

### E3. Teaching the model — *after M1*
A short chapter for the course: agents, objects, handles, and why the
structure of a system says things no check on its messages can.

---

## Dependencies at a glance

```
Start now:   M1    M3+I6    S1    S3 (design)    I1
              |      |       |      |             |
         M2, M4, M5  |      S2 ----+            I2, I3, I4
              |      |       |                    |
             M6      |      S4 <--- S3 data       I5
                     |       |
                     +----> S5 <--- I1, I2, I4
                             |
                            S6        E1 as results arrive
                                      E2 (I1, I2, S1)   E3 (M1)
```

## Changes from the 14 December plan

| 14 Dec step | Now | Why |
|---|---|---|
| A1–A3 census and vocabulary | S2, small | crowded (PolicyGuard, ActPlane); kept only to test the vocabulary |
| A4 gallery offices | S1, with several timestamped sources | the benchmark's core |
| A5 progress requirements | M6 and S3 (stalls) | — |
| B1, B2, B3 | I1, I2, I3 | infrastructure, not a contribution: crowded (NOMOS, FORGE, Progent) |
| B4 dependence checker | I6, with M3 | the least crowded direction |
| B5 parser for pattern lines | Later | a convenience; models will do it |
| B6 month-long runs | S5 | — |
| B7 progress check | I5 | — |
| C1 English to patterns | Later | ages: models will do it |
| C2 examples near the boundary | Later | useful, not central |
| C3 usability study | Later | slow, needs IRB approval, tied to the course |
| C4 violations as they happen | Later; drift is measured in S4 | — |
| D1–D5 theory | M1–M6 | now the main output |
| — | M5, I4, S3 | new: consistent views, decision provenance, the hard cases |
| E1 publish the corpus | S6, the benchmark | — |

## Later

Kept, not scheduled: translating free English into pattern lines with a
model (old C1); a parser that wires checks from pattern lines (old B5);
generating example runs near a rule's boundary so a person can check a
specification by examples (old C2); a usability study of how people
write specifications, which needs Caltech IRB approval before any
recruiting, with participation voluntary and separate from grades (old
C3); and a view of refusals as they happen, with a way to mark a refusal
wrong (old C4).

## What each student needs from us

- A short brief for their step, a recorded example to start from, and an
  hour a week with Mani or Jeffrey.
- For steps with real model calls (S1, S5): an OpenRouter key with a
  spending limit, held in their environment, never in the repository.
- Code goes in `research/<strand><step>/`, each with a README and tests
  that run on a scripted model.

## What is not yet checked

- Whether consistent views or decision cuts have been studied for agent
  systems. We know the classical work (global snapshots; optimistic
  concurrency; multi-object compare and set) and Khan (2026) on isolation
  levels for agents sharing cells, which is about correct state, not
  about what a decision knew. Search before M5.
- Whether a benchmark of long-running, multi-source streams exists.
  WorkBench, TAMAS and HARP are task-based; we found none that replays
  weeks of input. Search before S1 is described publicly.
- Whether runtime progress checks by variant metrics exist (M6).
- Whether a published specification language already covers the
  vocabulary: AgentSpec (ICSE 2026), Progent, AgentFlow (arXiv
  2608.22868). None found targets long-running systems.
- Numbers quoted from papers in `overlap_check_enforceability.md` came
  partly from summaries and must be checked against the papers before
  anything is cited.
