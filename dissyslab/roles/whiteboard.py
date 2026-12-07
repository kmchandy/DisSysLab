"""
---
emits: a shared whiteboard with two operations, read and write; knows when the talking has stopped
kind: author
---
Arguments: members -- the names of the agents that use the board, for
example ["Pip", "Quinn", "Rae", "Judy"].

A generic whiteboard. You do not usually declare it yourself: a
whiteboard app (whiteboard.md) declares one. It knows nothing about any application: not cakes,
not detectives, not verdicts. It is one agent with one inbox, so it
handles one message at a time, and each operation is atomic.

It receives three kinds of message, each with "op" and "from" (the name
of the member that sent it):

- {"op": "read", "from": X}: the board replies to X with every note,
  the count n of notes written so far, and whether it has terminated:
  {"to": X, "n": n, "notes": [...], "terminated": false}.
- {"op": "write", "from": X, "read": m, ...}: the board adds a note,
  number n + 1, with "by": X, "read": m (how many notes X had read when it
  wrote), and every other field of the message (the note itself).
- {"op": "nothing", "from": X, "read": m}: X read the board after m
  writes and had nothing to add. The board records that, and nothing
  else changes: "nothing" is not a note and does not change n.

Termination. The board has terminated when every member's last
"nothing" was about the board as it is now: for every member X, X's last
"nothing" had "read" equal to n. Then every member has read every note
and had nothing to add, no member is about to write (one that was would
have read an older board), and a member that said "nothing" about a board
says it again if it reads the same board again (each member promises
that). So nothing will ever be written again. The board then sends the
final board to the report, {"to": "report", "n": n, "notes": [...]}, and
every later read says "terminated": true.

The board never sends anything it was not asked for, except the report.
"""


class Board:
    def __init__(self, members):
        if not members or not all(isinstance(m, str) for m in members):
            raise TypeError("members= is a list of names, e.g. [\"Pip\", \"Quinn\"]")
        self.members = list(members)
        self.notes = []          # the board
        self.nothing = {}        # member -> the n of the board it last said "nothing" about
        self.terminated = False

    def __call__(self, item):
        op, who = item.get("op"), item.get("from")
        if who not in self.members:
            raise ValueError(f"{who!r} is not a member of this board: {self.members}")
        n = len(self.notes)

        if op == "read":
            return [{"to": who, "n": n, "notes": list(self.notes),
                     "terminated": self.terminated}]

        if op == "write":
            if self.terminated:
                raise ValueError(f"{who} wrote after the board terminated; "
                                 "a member broke its promise")
            note = {k: v for k, v in item.items() if k not in ("op", "from", "send", "read")}
            self.notes.append({"n": n + 1, "by": who, "read": item.get("read", 0), **note})
            return []

        if op == "nothing":
            self.nothing[who] = item.get("read", 0)
            if not self.terminated and all(self.nothing.get(m) == n for m in self.members):
                self.terminated = True
                return [{"to": "report", "n": n, "notes": list(self.notes)}]
            return []

        raise ValueError(f"unknown op {op!r}: a board does read, write and nothing")
