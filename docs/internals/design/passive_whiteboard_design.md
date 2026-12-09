# A passive whiteboard: design (9 Dec 2026)

Status: **design only, no code. For after the 2.0.0 release** (Mani,
9 Dec 2026), as 2.1.0, out before the course starts on 4 January.

## The model

A shared object is an abstract data type: state, and a set of atomic
operations. It does nothing by itself. Each agent is a sequential
machine that applies operations to shared objects, in any steps it
likes; the system is concurrent only because there are several agents.

Termination is the application's algorithm, not the object's. In the
cake room one agent decides (the judge writes the verdict); in another
app every agent may have to write something. A write that arrives after
the verdict is fine: the board is passive.

What the app does with its result (write a report, update a web page,
send an email) is also the app's: an agent does it, chosen by the app's
designer. The whiteboard provides no report of its own.

What changes from 2.0.0: today's board detects termination itself (the
`nothing` operation, "every member said nothing about the board as it is
now"), and sends the final board to `report.jsonl` unasked. Both go. The
board keeps two operations, `read` and `write`, and sends nothing except
replies to reads.

## The pieces

```
start ──► Pip ──► PipOut ─.board──► Board ──► Rex ─.Pip──► Pip
                    │ .role ──► PipRole ──► Pip
                    │ .alarm ─► Pip_alarm ─► Pip
                    └ .out ───► (a sink the app's designer names, if any)
```

No new agent. The `report` sink and `Rex.report` go. A member gets an
`out` outbox only if the app connects it to something (section 5).

### 1. The board (`dissyslab/roles/whiteboard.py`)

```python
class Board:
    def __init__(self, members):          # names that may use the board
        self.members = list(members)
        self.notes = []

    def __call__(self, item):
        op, who = item.get("op"), item.get("from")
        if who not in self.members:
            raise ValueError(...)          # as now
        n = len(self.notes)
        if op == "read":
            return [{"to": who, "n": n, "notes": list(self.notes)}]
        if op == "write":
            note = {k: v for k, v in item.items() if k not in ("op", "from", "send", "read")}
            self.notes.append({"n": n + 1, "by": who, "read": item.get("read", 0), **note})
            return []
        raise ValueError(f"unknown op {op!r}: a board does read and write")
```

Removed: `nothing`, `terminated`, the error on a write after
termination, and the report. A note keeps `"read"` (how many notes its
writer had read), which the stale-read lessons use.

### 2. A member's role: the LLM may stop

The role's reply gains one field, `stop (yes | no)`, beside `post`:

```
out: post (yes | no), stop (yes | no), suspect (...), note (text, at most 600 chars)
```

`stop: yes` means "I am finished". It may come with a note (the judge's
verdict is `post: yes, stop: yes`) or without one. Once a member has
stopped, it is never asked again and never restarted.

(Mani, 9 Dec: the field is `stop`, not a boolean `terminated`; it
matches `post (yes | no)`.)

### 3. The member (`dissyslab/roles/whiteboard_member.py`)

New setting `max_reads` (default 30). State: `seen`, `last_note`,
`written` as now, plus `board` (the notes it last read), `reads` and
`stopped`.

| It receives | It does |
|---|---|
| anything, after it has stopped | nothing: returns `[]` |
| the start signal | asks its role about the empty board |
| its role's reply | if `post` is yes and `written < max_notes`: writes the note. Then, if `stop` is yes **or** `written == max_notes`: **stops**. Otherwise sets its alarm |
| a wake-up | `reads += 1`; reads the board |
| the board | remembers it. If it holds a note by someone else that it has not seen: asks its role. Otherwise, if `reads >= max_reads`: **stops**. Otherwise sets its alarm |

**Stops** means: set `stopped`, set no alarm, and, if the app connected
this member's `out` (section 5), send one message there:

```
{"send": "out", "by": "Judy", "last_note": {...}, "board": [...], "why": "stop" | "max_notes" | "max_reads"}
```

`board` is the board as this member last read it, and `last_note` its
own last note, which may have been written after that read. Since it
sets no alarm and is waiting for nothing, nothing will wake it again.

Why `max_reads` is needed although the LLM can stop: a member asks its
LLM only when the board has changed (so an idle office costs nothing).
If nobody writes, no LLM is asked, none can say stop, and every member
polls for ever. `max_reads` is the Python bound that ends every run
however the LLMs behave; `max_notes` alone does not, because a member
that never writes never reaches it.

Removed: the `nothing` message and "the promise" in the docstring.

### 4. When the office ends

When every member has stopped, no alarm is set and every agent is idle,
so the runtime's own quiescence ends the run, as it does for any office.
No agent detects this; nothing needs to.

### 5. Acting on the result: the app's designer chooses

`whiteboard.md` keeps `members:` and may add `sinks:` and
`connections:`, written as in an office file. A connection names a
member and a sink:

```
members:
    Pip:  door_detective(initial="...")
    ...
    Judy: judge(initial="")

sinks:
    verdict: jsonl_recorder(path="verdict.jsonl")

connections:
    Judy -> verdict
```

`Judy -> verdict` means: when Judy stops, her message (section 3) goes
to `verdict`. Any sink will do: a recorder, `gmail_sink`, a webhook, a
local Python sink. A member with no connection sends nothing when it
stops. Two members may share a sink, and one member may go to several
(`Judy -> verdict, email`).

Only `member -> sink` connections are allowed; anything else is an
error naming that rule ("a whiteboard app connects a member to a sink;
for any other wiring, write an office.md, starting from `dsl expand`").
An app that needs more than this is written as an office.

The expansion turns `Judy -> verdict` into `JudyOut.out -> verdict`, and
gives Judy's member agent `acts=True` so that it sends the message (a
member without a connection must not send to an outbox nobody reads).

### 6. The expansion (`dissyslab/office/whiteboard.py`)

- `SETTINGS` gains `"max_reads": 30`; validated like `max_notes`.
- `FIXED_NAMES` loses `"report"`; `REPORT` goes.
- The parser accepts the sections `members:` (required, first),
  `sinks:` and `connections:` (optional). Sinks are parsed as in an
  office; each connection is `Member -> sink[, sink]`.
- `report` and `Rex.report -> report` go.
- For each connected member: `acts=True` on its `whiteboard_member`,
  and `{member}Out.out -> sink` for each of its sinks.
- `dsl check` checks the sinks as in any office (paths, `in:` of a local
  sink).

### 7. The gallery apps

Each prompt gets the `stop` field in its `out:` line and one paragraph
saying when to stop:

- cake_room: the judge stops when it writes the verdict; a detective
  stops when the board holds the judge's verdict. `whiteboard.md` adds
  `sinks: verdict: jsonl_recorder(path="verdict.jsonl")` and
  `Judy -> verdict`. `show.py` reads `verdict.jsonl`: the board as Judy
  read it, and her verdict. Old `report.jsonl` files (the recorded
  traces) still read, since a record with `notes` is shown as before.
- meeting_room: Sam stops when it writes the day; a planner stops when
  the board holds Sam's day. `Sam -> day` to `day.jsonl`, likewise.

## Code, ready to type

### The member

```python
_NOT_THE_NOTE = ("send", "initial", "board", "last_note", "post", "stop", "to")


class Member:
    def __init__(self, name, initial="", polling_interval=2, max_notes=5,
                 max_reads=30, acts=False):
        self.name, self.initial = name, initial
        self.polling_interval, self.max_notes = polling_interval, max_notes
        self.max_reads, self.acts = max_reads, acts
        self.seen = 0          # the n of the last board this member read
        self.board = []        # the notes of that board
        self.last_note = {}
        self.written = 0
        self.reads = 0
        self.stopped = False

    def __call__(self, item):
        if self.stopped:
            return []                                  # never restarted
        if "post" in item:
            return self._role_replied(item)
        if item.get("type") == "wake_up":
            self.reads += 1
            return [self._to_board("read")]
        if item.get("type") == "alarm_error":
            raise ValueError(f"{self.name}'s alarm: {item.get('error')}")
        if "notes" in item:
            return self._board_read(item)
        if item.get("signal") == "start":
            return [self._ask_role([])]
        raise ValueError(f"{self.name} cannot tell what this message is: {sorted(item)}")

    def _role_replied(self, item):
        out = []
        if item["post"] == "yes" and self.written < self.max_notes:
            note = {k: v for k, v in item.items() if k not in _NOT_THE_NOTE}
            self.last_note = note
            self.written += 1
            out.append(self._to_board("write", read=self.seen, **note))
        if item.get("stop") == "yes":
            return out + self._stop("stop")
        if self.written >= self.max_notes:
            return out + self._stop("max_notes")
        return out + [self._alarm()]

    def _board_read(self, item):
        n, notes = item["n"], item["notes"]
        new = any(note["n"] > self.seen and note["by"] != self.name for note in notes)
        self.seen, self.board = n, notes
        if new:
            return [self._ask_role(notes)]
        if self.reads >= self.max_reads:
            return self._stop("max_reads")
        return [self._alarm()]

    def _stop(self, why):
        self.stopped = True
        if not self.acts:
            return []
        return [{"send": "out", "by": self.name, "why": why,
                 "last_note": self.last_note, "board": self.board}]

    def _ask_role(self, notes):
        return {"send": "role", "initial": self.initial, "board": notes,
                "last_note": self.last_note}

    def _to_board(self, op, **fields):
        return {"send": "board", "op": op, "from": self.name, **fields}

    def _alarm(self):
        return {"send": "alarm", "wake_me_in": self.polling_interval}
```

Notes:
- The write is sent before the stop's `out` message, in one list, so a
  sink sees the member's final note on the board only if it reads the
  board later; `last_note` carries it either way.
- `stop` without `post` is allowed: a detective that reads the verdict
  replies `post: no, stop: yes`.
- A role whose `out:` has no `stop` never stops by itself; its member
  stops at `max_notes` or `max_reads`. Old roles therefore still run.
- The role's contract stays the place where `stop (yes | no)` is checked:
  a reply `stop: "maybe"` is refused, as `post: "maybe"` is now.

### The parser

`parse_whiteboard_text` returns `(members, sinks, links)` instead of
`members`:

- `sinks`: `Declaration`s, parsed with `syntax._parse_declaration(code,
  line, raw, "sinks")`, as in an office.
- `links`: `(member, sink, line)`, from lines `Member -> sink[, sink]`
  under `connections:`. Errors, each naming its line:
  - the left side is not a member: "'X' is not a member: a whiteboard
    app connects a member to a sink."
  - the right side is not a sink declared under `sinks:`: same sentence,
    with "'Y' is not a sink under sinks:".
  - a port (`Judy.out`), a chain (`a -> b -> c`) or a fan-in: "a
    whiteboard app connects a member to a sink; for any other wiring,
    write an office.md, starting from `dsl expand`."
- Sections must come in the order `members:`, `sinks:`, `connections:`;
  the last two are optional, and `connections:` without `sinks:` is an
  error.
- A sink name may not be a member name, an expansion name, or a fixed
  name.

`expand(members, sinks, links)` adds the sinks, sets `acts=True` on
every linked member, and adds `{member}Out.out -> sink` per link.
`office_text` prints them like the rest. `load.py`'s caller changes with
the return value.

### The tests

Unit, `tests/unit/test_whiteboard.py` (board and member):
1. read returns every note and `n`; write appends with `n`, `by`, `read`;
   no reply carries `terminated`; an unknown op and a stranger are
   refused.
2. A write after any number of reads is accepted (the board is passive).
3. Member, `stop: yes` with `post: yes`: writes, then stops; sets no
   alarm; a later wake-up, board or start returns `[]`.
4. `stop: yes` with `post: no`: stops without writing.
5. `max_notes`: the n-th write stops it with `why: "max_notes"`.
6. `max_reads`: with an unchanging board, it stops on the read that
   reaches the bound, and asked its role no more often than the board
   changed.
7. `acts=False`: stopping sends nothing; `acts=True`: one `out` message,
   with `board` the last board read and `last_note` its own last note.
8. A role reply with no `stop` field: the member runs on until a bound.

Unit, `tests/unit/test_whiteboard_app.py` (parser and expansion):
9. `members:` only: no sinks, no `out` connections, no `acts`.
10. `sinks:` and `Judy -> verdict`: `acts=True` on Judy only,
    `JudyOut.out -> verdict` present, `dsl check` clean.
11. Each error in "The parser" above, with its line.
12. `max_reads` validated as `max_notes` is.

End to end (`tests/e2e/test_cake_room.py`, `test_meeting_room.py`,
scripted model):
13. The judge's scripted reply `post: yes, stop: yes`; the detectives'
    later replies `post: no, stop: yes`. The run ends; `verdict.jsonl` has
    one record by Judy with `why: "stop"`.
14. A script in which nobody ever stops: the run still ends, every member
    by `max_reads` (keep `polling_interval` small).

Mutation-check: delete each of the three stop branches and the `acts`
test in turn; some test must fail each time.

### The prompts

Detective (cake room), added to each detective role:

> Read the board. If Judy, the judge, has written her verdict, you are
> finished: reply `"post": "no", "stop": "yes"`. Otherwise
> `"stop": "no"`.

Judge:

> When you write your verdict, reply `"post": "yes", "stop": "yes"`.
> Until then, `"stop": "no"`.

Planner and Sam (meeting room): the same two paragraphs, with "Sam has
written the day" and "when you write the day".

## What to change, in order

1. Board, member, expansion and parser; their unit tests
   (`tests/unit/test_whiteboard.py`, `test_whiteboard_app.py`).
   Mutation-check the member's three stop branches (`stop`, `max_notes`,
   `max_reads`) and the `acts` branch: each must be taken in some test.
2. Gallery roles, `whiteboard.md` files and `show.py` (cake_room,
   meeting_room), and the fake-model scripts in
   `tests/e2e/test_cake_room.py`, `test_meeting_room.py`.
3. The Python Sam in `tests/integration/microcourse_offices/python_scheduler`
   and `test_whiteboard_microcourse.py`.
4. Pages: `course/microcourse_whiteboard.html` (the termination and
   "promise" screens), `course/lab2.html`, `course/Whiteboard.html`
   (Class 6). The recorded traces stay: their notes are still valid
   examples of a board and of stale reads; the text about how the run
   ended changes. Tests that quote those pages change with them.
5. `dsl expand` output wherever it is quoted (the agent count changes:
   the `report` sink goes, an app's own sinks come).
6. STATUS, the grammar reference (`dissyslab/reference/grammar.md`), the
   gallery READMEs, and this file's status line.

## Not changed

The alarm, the role contract machinery, the runtime's own quiescence,
and the office language.
