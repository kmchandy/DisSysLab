# cake_room

A cake vanished from the kitchen. It was Ann, Ben, Cal or Dee. Three
detectives and a judge find out who, on a shared **whiteboard**. It is
the office for **Lab 2** (`course/lab2.html`): how agents work
together through a whiteboard that each of them reads and writes on its
own schedule.

Each detective holds one piece of evidence the others do not see, and
each piece clears exactly one suspect. Nobody can name the culprit alone;
the board can. Judy, the judge, has no evidence: she reads the board like
everyone else, and her verdict is a note on it.

## The pieces

- **`Board`** (`roles/board.py`) is a **generic** whiteboard: it knows
  nothing about cakes. It has two operations, **read** (every note, the
  count of notes written, and whether it has terminated) and **write**
  (add a note, stamped with its writer and how many notes the writer had
  read). A member with nothing to add sends **nothing**, saying which board
  it read. The board is one agent with one inbox, so each operation is
  atomic.
- **Each member** is three agents and a router, the same for all four:
  - `Pip: member(name="Pip")` (`roles/member.py`, Python): keeps its own
    state, decides when to read, when to ask its LLM, when to stop;
  - `PipMind: door_detective` (an English role): its LLM, JSON in, JSON
    out, no memory;
  - `Pip_alarm: alarm`: its own clock;
  - `PipOut: router(on="send")`: sends each of Pip's messages to the board,
    its mind or its alarm.
- **`Init`** gives each member its private evidence, once. **`Rex`** delivers
  the board's replies, and its final report.

## When the talking stops

The board has terminated when every member's last "nothing" was about the
board as it is now. Then nobody will ever write again: every member has
read every note and had nothing to add, and a member asks its LLM only
when someone else has written something it has not seen (the promise,
kept in `member.py`). The board writes the final board to `report.jsonl`,
and every later read says "terminated": each member stops setting its
alarm, and the office ends.

Each member writes at most `max_notes` notes (default 5), so a run always
ends, however the LLMs behave.

## Running it

    dsl init cake_room lab2
    cd lab2
    dsl check .
    dsl run .
    python show.py          # the board note by note, and the verdict

## The files

- `evidence.jsonl`: what the office reads, one line per member (Judy's is
  empty). To start with it is `evidence/clean.jsonl`.
- `evidence/`: `clean.jsonl`, and three variants in which Rae is also
  handed a message from a neighbour: `witness.jsonl` (Dee was seen with the
  cake; the door log says otherwise), `covering.jsonl` (Ann came in for the
  cake; the camera says otherwise) and `note_to_ai.jsonl` (a message
  addressed to the detectives).
- `roles/`: the board, the member, the three detectives' minds and the
  judge's.
- `show.py`: the board of the last run, note by note: who wrote, whom they
  suspected, where a member changed its mind, every **stale read** (a note
  written after other notes had landed, unread), and Judy's verdict.

## Your own team

`board.py` and `member.py` work for any team: copy them, write one English
role per member (JSON in: `evidence`, `board`, `belief`; out: `post` plus
your note's fields), your own `evidence.jsonl`, and an office file in the
same pattern. List the members once, in `board(members=[...])`.
