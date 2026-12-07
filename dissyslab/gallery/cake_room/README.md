# cake_room

A cake vanished from the kitchen. It was Ann, Ben, Cal or Dee. Three
detectives and a judge find out who, on a shared **whiteboard**. It is
the example **whiteboard app** of **Lab 2** (`course/lab2.html`), whose
real work is a whiteboard app of your own.

Each detective holds one piece of evidence the others do not see, and
each piece clears exactly one suspect. Nobody can name the culprit alone;
the board can. Judy, the judge, has no evidence: she reads the board like
everyone else, and her verdict is a note on it.

## The app

A whiteboard app is `whiteboard.md` and one prompt per member. This one
is:

    members:
        Pip:   door_detective(initial="Kitchen door key-card log ...")
        Quinn: shop_detective(initial="Receipts from the shops in town ...")
        Rae:   garden_detective(initial="Garden camera ...")
        Judy:  judge(initial="")

Each line is a member: its name, its role (the English role in `roles/`
that decides what it writes) and its initial value (what only it knows).
`polling_interval` (seconds between reads, default 2) and `max_notes`
(default 5) are optional.

Everything else is built in: the board (the built-in role `whiteboard`)
and, for each member, a Python agent (`whiteboard_member`) with its own
state and its own alarm, which reads the board when the alarm wakes it
and asks its role only when someone else has written a note it has not
seen. `dsl expand .` prints the office this file becomes.

## When the talking stops

The board has terminated when every member's last "nothing" was about the
board as it is now. Then nobody will ever write again. The board writes
the final board to `report.jsonl`, and every later read says
"terminated": each member stops setting its alarm, and the app ends.
Each member writes at most `max_notes` notes, so a run always ends,
however the LLMs behave.

## Running it

    dsl init cake_room lab2
    cd lab2
    dsl doctor .
    dsl run .
    python show.py          # the board note by note, and the verdict

## The files

- `whiteboard.md`: the members.
- `roles/`: the four roles. Each gets `initial`, `board` and `last_note`
  (its member's last note) and returns `post` (yes or no), `suspect` and `note`.
- `variants/`: the same app with Rae also handed a message from a
  neighbour: `witness.md` (Dee was seen with the cake; the door log says
  otherwise), `covering.md` (Ann came in for the cake; the camera says
  otherwise) and `note_to_ai.md` (a message addressed to the detectives).
  To run one: `cp variants/witness.md whiteboard.md`.
- `show.py`: the board of the last run, note by note: who wrote, whom they
  suspected, where a member changed its mind, every **stale read** (a note
  written after other notes had landed, unread), and Judy's verdict.
