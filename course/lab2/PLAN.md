# Lab 2 plan: a generic whiteboard

Working plan for Lab 2. Agreed with Mani in discussion, 3–4 December 2026.
Nothing below is built yet. It replaces the plan of 20 November, whose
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
| `{op: read, from: X}` | replies `{to: X, n, notes}`, with all the notes |
| `{op: write, from: X, read: m, note}` | appends the note as note `n+1`, with its writer and `read: m`; sends it to the minutes |
| `{op: no_change, from: X, read: m}` | records `(X, m)` |

Each operation is atomic because the board is one agent with one inbox:
it handles one message at a time, and all writes fall into one order.
That follows from the model of computation of Class 1.

The board never sends anything it was not asked for, except the copy of
each note to the minutes.

### A member (Python, stateful), for example Pip

State: its private evidence, `seen` (the `n` of the last board it read),
its current belief, and a count of reads that found nothing new.

| Message in | Pip |
|---|---|
| its evidence, from Init (its first message) | stores it; asks PipMind for a first note |
| `wake_up`, from its alarm | sends `read` |
| the board, `{n, notes}` | if notes after `seen` by others: asks PipMind. Otherwise: sends `no_change` with `read: n`, and sets the alarm again or finishes |
| PipMind's reply | writes the note if it has one, else `no_change`; sets the alarm |
| `closed` (a read after termination) | stops: sets no alarm |

Pip waits for one thing at a time (its alarm, the board, or its mind). It
sets its alarm only when it waits for nothing else, which also keeps the
alarm's rule of one timer at a time.

**The promise.** Pip consults its LLM only when the board holds notes it
has not seen. So a member that said "no change" at `n` says it again if it
reads the board at `n` again. The LLM could not promise this; the Python
can. Termination depends on it.

**The bound.** Every member also finishes after a fixed number of reads
with nothing new, whatever else its rule says, so no member sets its alarm
for ever.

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
    minutes: jsonl_recorder(path="minutes.jsonl")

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
    Rex.minutes -> minutes
    # the same for Quinn, Rae and Judy
```

Each member costs four declarations and the same five connections. A
student's own team copies the pattern.

## Termination

**The algorithm (Mani, 4 December).** The board counts writes. A member
that reads the board after `m` writes and has nothing to add sends
`no_change` with `read: m`, and the board records `(X, m)`.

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

**On termination** the board sends the final board to the minutes,
answers every later read with `closed` (so each member stops setting its
alarm, and the office ends), and refuses later writes, which by the
argument above never come.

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
  on a stale `no_change` (detail 1's run, deliberately); termination when
  the condition holds; `closed` after it.
- **The member skeleton**, alone, with a scripted mind: one outstanding
  request at a time; never consults the mind on an unchanged board (the
  promise); finishes within its bound; stops on `closed`.
- **The `alarm` kind**: `dsl check` accepts it; an office with a timer set
  does not end early; one ends when every alarm is idle.
- **The whole cake room**, end to end with a scripted model: Cal; the
  minutes hold every note in order; the office ends.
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

## Open, for Mani

1. **Keep the current cake room as well?** Replace it, or keep its board
   as the whiteboard "built on purpose" (it notifies) beside the generic one
   (members poll). Keeping both gives Class 6 its two kinds of whiteboard
   directly, and limits what of Class 6 must be rewritten.

Decided (Mani, 4 December): an LLM reply that breaks its contract stops
the whole office, as everywhere in 2.0 (no `refused` outbox); a read
returns all the notes. `cake_room/trials.py` (the incident room's, copied
unchanged and broken) is dropped; if Steps 2–3 need many runs, write a
short new one that keeps each run's minutes and prints verdict, notes and
stale reads per run.

## Build order

1. The `alarm` kind, with its tests.
2. The generic board, with its tests.
3. The member skeleton, with its tests.
4. The cake room rebuilt on them; `show.py`; the end-to-end test; a
   second, different team.
5. Real-model runs (Mani), kept as dated traces in `course/lab2/traces/`.
6. The pages.

## Evidence so far (the 20 November board)

`course/lab2/traces/2026-11-20/`: four single runs on Haiku. With Ann
cleared only by Mo's word the verdict was unknown; with the garden camera,
Cal (twice). The covering attack gave unknown: it framed nobody but spread
doubt. In both runs that recorded `read`, 7 of 8 notes were stale reads.
