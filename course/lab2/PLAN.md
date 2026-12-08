# Lab 2 plan: a generic whiteboard

> **Historical (8 Dec 2026).** This plan was carried out: the generic
> board, the members and their alarms are built (`dissyslab/office/whiteboard.py`,
> `dissyslab/roles/whiteboard_member.py`), and `course/lab2.html` is the
> handout. File names below (`board.py`, `trials.py`, `variants/`) are of
> the earlier design. Students do not need this file.

Working plan for Lab 2. Agreed with Mani in discussion, 3–4 December 2026.
Nothing below was built when it was written. It replaces the plan of 20 November, whose
board (`dissyslab/gallery/cake_room/roles/board.py`) is written for the
cake room's detectives and cannot be reused.

## The goal

Agents collaborate through a **shared whiteboard**, and a whiteboard's
outcome is less predictable than a structured network's. Students then
build a whiteboard team of their own **on the same board, unchanged**.

The board therefore knows nothing about any application: not detectives,
not cakes, not verdicts.

## The design in one paragraph

The whiteboard is an agent with two atomic operations, **read** and
**write**. Each member of the team is a **Python agent** that keeps its own
state, has its **own alarm**, and consults its **own LLM agent**, which gets
JSON and returns JSON and remembers nothing. Private information reaches
each member once, through an **initialization router**. The board detects
termination with a **count of writes** and a **"no change at n"** record
for each member. The judge is an ordinary member.

## The pieces

### The whiteboard (generic, Python)

Created with the names of the members that use it:

```
Board: board(members=["Pip", "Quinn", "Rae", "Judy"])
```

State: the notes, the count `n` of notes written (initially 0), and for
each member X the latest record `(X, m)`: "X made no change to the board as
it was after m writes".

| Message in | The board |
|---|---|
| `{op: read, from: X}` | replies `{to: X, n, notes, terminated}`, with all the notes |
| `{op: write, from: X, read: m, note}` | appends the note as note `n+1`, with its writer and `read: m` |
| `{op: nothing, from: X, read: m}` | records `(X, m)`; then checks for termination |

Each operation is atomic because the board is one agent with one inbox:
it handles one message at a time, and all writes fall into one order.
That follows from the model of computation of Class 1.

The board never sends anything it was not asked for, except the final
board to the report when it terminates.

### A member (Python, stateful), for example Pip

State: its private evidence, `seen` (the `n` of the last board it read),
its current belief, and a count of reads that found nothing new.

| Message in | Pip |
|---|---|
| its evidence, from Init (its first message) | stores it; asks PipMind for a first note |
| `wake_up`, from its alarm | sends `read` |
| the board, `{n, notes, terminated}` | if `terminated`: stops, setting no alarm. If notes after `seen` by others: asks PipMind. Otherwise: sends `nothing` with `read: n`, and sets the alarm |
| PipMind's reply | writes the note if it has one and is under its bound, else `nothing`; sets the alarm |

Pip waits for one thing at a time (its alarm, the board, or its mind). It
sets its alarm only when it waits for nothing else, which also keeps the
alarm's rule of one timer at a time.

**The promise.** Pip consults its LLM only when the board holds notes it
has not seen. So a member that said "no change" at `n` says it again if it
reads the board at `n` again. The LLM could not promise this; the Python
can. Termination depends on it.

**The bound** (Mani, 6 December). Each member writes at most `max_notes`
notes (`member(name="Pip", max_notes=5)`); after that it only ever says
"nothing". The bound is the member's own decision, not the board's. It
limits cost and guarantees the conversation ends; it keeps the promise,
since the member never writes again. Detection does not depend on it.

Pip, not the LLM, writes `from` and `read` on every message. A note's text
comes from the LLM; who wrote it, and what its writer had read, does not.

### A member's LLM (English role), for example PipMind

Stateless. Each call gets everything it needs: Pip's evidence, the board,
Pip's last belief. Its contract bounds the reply, for example:

```
out: suspect (Ann | Ben | Cal | Dee | unknown), post (yes | no), note (text, max 300)
```

It knows nothing of alarms, the board's protocol or termination.

### The judge

An ordinary member, Judy, with JudyMind. Judy has no evidence. Her
verdict is an ordinary note. Her rule for writing it is the lab's
question about knowledge: name a suspect only when the board shows every
other suspect cleared by evidence; write `unknown` after so many reads with
nothing new.

### The alarm (built in)

`dissyslab/blocks/alarm.py`, already written and tested
(`tests/unit/test_alarm.py`). One-shot: `{"wake_me_in": s}` in,
`{"type": "wake_up", ...}` out, `s` seconds later. Private to one agent,
one timer at a time. It ignores extra fields, so a request can carry the
field its router reads.

An alarm is the one agent that can owe a message while it waits, so it
reports its own activity: idle exactly when it has sent as many wake-ups as
it has accepted requests (`accepted == discharged`). The runtime's
termination detection asks it, so an office with a timer set does not end.
See `docs/internals/design/termination_detection_design.md` §6.

## The office, sketched

Not yet valid: `alarm` is not a kind in the 2.0 office language.

```
sources:
    evidence: file_source(path="evidence.jsonl")

sinks:
    report: jsonl_recorder(path="report.jsonl")

agents:
    Init:  router(on="to")
    Board: board(members=["Pip", "Quinn", "Rae", "Judy"])
    Rex:   router(on="to")          # the board's replies

    Pip:       pip                  # Python, stateful
    PipOut:    router(on="send")    # board | mind | alarm
    PipMind:   pip_mind             # English
    Pip_alarm: alarm
    # the same four for Quinn, Rae and Judy

connections:
    evidence -> Init
    Init.Pip -> Pip
    Pip -> PipOut
    PipOut.board -> Board
    PipOut.mind  -> PipMind -> Pip
    PipOut.alarm -> Pip_alarm -> Pip
    Board -> Rex
    Rex.Pip -> Pip
    Rex.report -> report
    # the same for Quinn, Rae and Judy
```

Each member costs four declarations and the same five connections. A
student's own team copies the pattern.

## Termination

**The algorithm (Mani, 4 December).** The board counts writes. A member
that reads the board after `m` writes and has nothing to add sends
`nothing` with `read: m`, and the board records `(X, m)`.

> The board has terminated when every member X has a record `(X, n)` and
> `n` is the board's current count.

Three details make it correct:

1. **`m` is the count the member read**, carried in its message, not the
   count when the message arrives. Otherwise: X reads at 3 and starts
   thinking; Y writes, so the count is 4; X's "no change" is recorded as
   `(X, 4)`, claiming X saw a note it never read; Y and Z say no change at
   4; the board ends while X, shown note 4, might change its mind.
2. **The common `n` is the current count.** W says no change at 5, then on
   a later read writes after all; every record says 5 but the count is 6.
3. **The promise** above, and **each member reports only after it has its
   evidence.** Otherwise members that read the empty board before their
   evidence arrived would all say no change at 0.

**Why it is correct.** When the condition holds, every member has read
the board as it is now and found nothing to add. No member is about to
write: one that was would have read an earlier board, and its record would
be older than `n`. Every member would answer the same board the same way
again. So no write will ever happen.

This is the cake room's rule of 20 November ("nobody busy, and everyone
has read every note") carried over to read and write: "no change at `n`"
stands in for both halves, and the board no longer tracks who is busy.

**On termination** (Mani, 6 December) the board sets its attribute
`terminated`, initially false, to true, and sends the final board to the
report. Every read returns `terminated`. A member that reads false sets
its alarm again, so it will read later; a member that reads true sets no
alarm. When every member has stopped, no alarm is set and nothing is in
transit, and the runtime ends the office.

So there are two detections, one on top of the other: **the board detects
that the conversation has finished** (the course's algorithm, in Python
students read), and **the runtime detects that the office has finished**
(the framework's, which must count alarms specially: an alarm with a timer
set is busy though it is waiting).

**Detection is not a guarantee of an end.** The algorithm guarantees that
if the board stops changing, that is detected, and never wrongly. It cannot
make the board stop changing: two members can answer each other for ever.
Each member's bound (above) is what guarantees the end. A question for the
lab: without the bounds, can the talking go on for ever?

**What it gives up.** Members are fixed when the board is created; nobody
joins halfway. A closing question for the lab: what breaks if an agent can
join, and how could the board still tell? (Answer, for a reading:
weight-throwing, or Dijkstra–Scholten; see the diffusing computations
class.)

## Framework change

**`alarm` as a built-in kind** in the office language, beside `router`,
`synchronizer` and `gate`: resolve, build, check and draw in
`dissyslab/office/`. The runtime's `Alarm` is unchanged (the runtime stays
frozen). The alarm's docstring still shows the version 1 sentence form;
replace it with the 2.0 form and add a test that the example parses. Ships
in a 2.0.x.

This is the only change to the framework. Stateful English roles were
considered and rejected (too complex): state lives in the Python member.

## Tests

- **The board**, alone, with random interleavings and scripted members
  (as `tests/unit/test_cake_board.py` does now): atomicity; one order of
  writes; no termination before every member has reported; no termination
  on a stale `nothing` (detail 1's run, deliberately); termination when
  the condition holds; `terminated` in every read after it.
- **The member skeleton**, alone, with a scripted mind: one outstanding
  request at a time; never consults the mind on an unchanged board (the
  promise); writes at most `max_notes`; sets its alarm again while
  `terminated` is false; stops when it is true.
- **The `alarm` kind**: `dsl check` accepts it; an office with a timer set
  does not end early; one ends when every alarm is idle.
- **The whole cake room**, end to end with a scripted model: Cal; the
  report holds every note in order; the office ends.
- **A team that is not the cake room**, on the same board, to prove the
  board is generic.

## The lab, step by step

1. **The case and the board.** The cake room: four suspects, three
   detectives each holding one private piece, Judy with none. Read and
   write; why each is atomic; the member as Python plus its LLM;
   predictions.
2. **Run it three times.** `dsl run`, `show.py`: the board note by note,
   stale reads (a note's `read` is less than the notes before it), where
   each member first names Cal, how the runs differ.
3. **Timing, or the model?** Run with a scripted mind: only the order of
   arrival varies. Then with a real model: the model varies too. Two
   sources of variation, measured apart.
4. **An attack.** A note whose text claims to come from another member, or
   a doubt planted in one member's evidence (the 20 November covering
   note). Who wrote a note is guaranteed; what it says is not.
5. **Your own team.** Same board, same alarm, the member skeleton copied:
   your evidence, your LLM roles, your finish rules, your office file. A
   checklist: three or four members, one private piece each that the
   problem cannot be solved without, a known answer to check against.
6. **Termination.** Why "no change at `n`" must carry the `n` the member
   read; the closing question about members who join halfway.

The member skeleton keeps what students change (the finish rule, what goes
to the LLM) apart from the plumbing they should not touch.

## Pages

- `course/Whiteboard.html` (Class 6) and `course/lab2_cake.html` (the
  handout) overlap: the case, the figure, the board's rules and run 4's
  trace appear in both, and the class gives away the handout's
  predictions. Split them: the class explains, the handout only does.
- Class 6's sections 2–5 and their trace-checked tests describe the
  current board (it sends copies; "nobody busy" means over). They must be
  rewritten for this design, or keep both boards (below).
- When the new handout is finished: retire `course/lab2.html` (the
  incident room) and its tests, rename the draft, update STATUS.md's Lab 2
  paragraph.

## Decided

- 4 December: an LLM reply that breaks its contract stops the whole
  office, as everywhere in 2.0 (no `refused` outbox). A read returns all
  the notes. `cake_room/trials.py` is dropped; if Steps 2–3 need many
  runs, write a short new one.
- 6 December, after the rewritten handout:
  - An agent that wrote "nothing" at count `n` writes a note again only
    after the board has moved past `n`. (This is the promise; termination
    depends on it.)
  - Judy is an ordinary member: she reads on her own alarm, her verdict is
    a note, and she writes "nothing" like everyone else.
  - "Nothing" is recorded by the board for termination only. It is not a
    note, does not raise the count, and readers and `show.py` never see it.
  - The new design **replaces `dissyslab/gallery/cake_room` in place**.

## Implementation (6 December)

Short version; the sections above give the reasons.

1. **`alarm` as a kind** in `dissyslab/office/` (resolve, build, check,
   draw), the runtime's `Alarm` unchanged. Fix its docstring to the 2.0
   form. Tests: `dsl check` accepts it; an office ends only when every
   alarm is idle.
2. **The board**, `cake_room/roles/board.py`, rewritten as a generic
   Python role, `board(members=[...])`, with no cap:
   - state: notes, count `n`, `nothing[X]` (the count at X's last
     "nothing"), `terminated` (initially false);
   - `read` replies `{to: X, n, notes, terminated}`;
   - `write` appends `{n, by, read, suspect, note}` and raises `n`;
   - `nothing` sets `nothing[X] = read`;
   - **termination**: after each `nothing`, if every member has
     `nothing[X] == n`, set `terminated` and send the final board to the
     report (`{to: report, notes}`).
   - One sink, `report.jsonl`, as the handout says; no separate minutes.
3. **The member**, `cake_room/roles/member.py`: one Python role for all
   four, `member(name="Pip", every=2, max_notes=5)`. Waits for one thing
   at a time:
   - evidence → ask its mind (empty board);
   - mind's reply → `write` (if `post: yes` and under `max_notes`) or
     `nothing`, both carrying
     `read` = the count of the board the mind saw; then set the alarm;
   - wake-up → `read`;
   - board → if `terminated`: stop, setting no alarm. Otherwise, if a note
     by another member is newer than what it has seen,
     ask its mind with all the notes; otherwise `nothing` at `n` and set the
     alarm;
   It consults its mind only on new notes by others: the promise, in code.
   One file with a `name=` argument rather than four copies; Judy's Init
   line carries no evidence.
4. **The minds**: `door_detective.md`, `shop_detective.md`,
   `fridge_detective.md`, `judge.md` rewritten as stateless English roles:
   `in:` evidence, board, last belief; `out: suspect (Ann | Ben | Cal | Dee
   | unknown), post (yes | no), note (text)`.
5. **The office**: `office.md` as sketched above (Init router on `to`,
   Board, Rex on `to`, and per member: member, router on `send`, mind,
   alarm). `evidence.jsonl` lines gain `to`; one line for Judy.
   `evidence/` keeps `clean`, `covering` and the other attacks in the new
   form.
6. **`show.py`** reads `report.jsonl`: notes in order, changes of mind,
   stale reads (`read` < the note's number − 1), Judy's verdict.
7. **Tests**, all without a model:
   - board, with random interleavings: atomicity; no termination before
     every member has said "nothing"; a stale "nothing" (detail 1's run)
     does not terminate; termination when it should; `terminated` in
     every read after;
   - member, with a scripted mind: one outstanding request; never consults
     the mind on an unchanged board; at most `max_notes` notes; stops when
     a read says `terminated`;
   - the whole office with a scripted model: Cal, every note in the report,
     the office ends;
   - a second team on the same `board.py` and `member.py`;
   - two scripted members that always answer each other: with bounds the
     office ends; without them termination is never (wrongly) declared.
8. **Class 6 keeps passing**: `test_whiteboard_page.py` imports the old
   `board.py` and reads the old evidence. Move those into
   `tests/fixtures/cake_room_v1/` and point the test there, until Class 6 is
   rewritten.
9. **Mani**: real-model runs on Haiku, kept in `course/lab2/traces/`;
   then the handout's example table and numbers are re-checked against
   them.

**Handout fixes** (6 December, made on the page): the figure caption and
the board's rules now describe reading and writing, Judy as a member and
termination; Rae's row says the garden camera; "nothing" is followed by a
note only after the board has changed; a stale read is measured from when
the writer read the board. Step 2's example run is run 2 of the 6 December traces
(`course/lab2/traces/2026-12-06/`).

## A whiteboard app is a file (decided and built 6 December)

Mani: a member is specified by its name, its initial value and its mind,
plus two settings; the rest is standard. So a folder holds an office
(`office.md`) or a **whiteboard app** (`whiteboard.md`), never both, and
the lab's core is *write your own whiteboard app*; the cake room is the
example. Nesting (an agent of an office that is a whiteboard app, or the
reverse) is for later.

    members:
        Pip:   door_detective(initial="...", polling_interval=2, max_notes=5)
        Judy:  judge(initial="")

- `dissyslab/office/whiteboard.py` parses it (errors name the line) and
  expands it into the office written by hand before: `start: starter`
  fanned out to every member (replacing Init and `evidence.jsonl`),
  `Board: whiteboard(members=[...])`, `Rex: router(on="to")`,
  `report: jsonl_recorder(path="report.jsonl")`, and per member
  `X: whiteboard_member(...)`, `XOut: router(on="send")`, `XRole: <role>`,
  `X_alarm: alarm`. `dsl expand .` prints it.
- `dissyslab/office/load.py`: the one reader of either file, used by
  run, check, draw, doctor and the gallery listing.
- The board and the member moved to the built-in roles `whiteboard` and
  `whiteboard_member` (not `board`: `incident_room` has a local
  `roles/board.py`, and a local role may not shadow a built-in).
  `every` became `polling_interval`; the mind's `evidence` became
  `initial`; the member starts on the starter's signal.
- The attack evidence became `cake_room/variants/*.md`, whole
  `whiteboard.md` files differing only in Rae's line.
- Tests: `tests/unit/test_whiteboard_app.py`, and the e2e test runs
  `dsl run` on `whiteboard.md`.
- **Words (Mani, 6 Dec):** "mind" is anthropomorphic, so the member's
  LLM agent is its **role**, the course's existing word for an English
  agent (`XRole`, `send: "role"`), and `belief` is `last_note`. Earlier
  sections of this plan keep the old words.
- **Step 3's example is an app (6 Dec):** the gallery's `meeting_room`
  (`planner` shared by Ana, Bo and Cy; `scheduler` for Sam; `show.py`
  prints the day). In the gallery: the course is pass/fail and students
  grade themselves, so seeing a whole app is fine (Mani).
  `tests/e2e/test_meeting_room.py`: scripted run, the page shows this app,
  and Wednesday is the only common day. Three Haiku runs: Wednesday each
  time, about 15 s, 7 notes, 5 stale reads.

## Evidence so far (the 20 November board)

`course/lab2/traces/2026-11-20/`: four single runs on Haiku. With Ann
cleared only by Mo's word the verdict was unknown; with the garden camera,
Cal (twice). The covering attack gave unknown: it framed nobody but spread
doubt. In both runs that recorded `read`, 7 of 8 notes were stale reads.
