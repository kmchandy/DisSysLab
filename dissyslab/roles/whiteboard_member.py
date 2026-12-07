"""
---
emits: one member of a whiteboard app: keeps its own state, reads the board when its alarm wakes it, and asks its own LLM what to write
kind: author
---
Arguments:
  name             -- this member's name, as the board knows it (e.g. "Pip");
  initial          -- what this member knows at the start, which no other
                      member sees (default "", nothing);
  polling_interval -- seconds between reads of the board (default 2);
  max_notes        -- the most notes this member will ever write (default 5).

You do not usually declare this role yourself: a whiteboard app
(whiteboard.md) declares one for each member. `dsl expand .` shows the
office it becomes.

A member is a Python agent with its own state, its own alarm and its own
role: an ordinary English role, an LLM agent, in roles/. The role gets
JSON ({"initial", "board", "last_note"}) and returns JSON ({"post": "yes"
or "no", plus the note's fields}), and remembers nothing. All the
decisions about time, reading and stopping are made here, in Python.

Every message it sends has "send": "board", "role" or "alarm", so a
router after it (on "send") delivers it.

What it receives, and what it does:

- The start signal, once. It asks its role about the empty board. The
  reply is its first note or "nothing", so every member writes at least
  once.
- Its role's reply (it has "post"). If "post" is "yes", and it has
  written fewer than max_notes notes, it writes the note on the board;
  otherwise it says "nothing". Either way it says which board it was
  about ("read"), then sets its alarm.
- A wake-up from its alarm: it reads the board.
- The board ({"notes": ...}). If the board has terminated, it stops: it
  sets no alarm, so nothing will wake it again. If another member has
  written a note it has not seen (and it may still write), it asks its
  role, giving it everything: what it knew at the start, the board, and
  its own last note. Otherwise it says "nothing" about this board and
  sets its alarm.

The promise. It asks its role only when the board holds a note by
someone else that it has not seen. So after saying "nothing" about the
board after n writes, it writes again only once the board has changed.
The board's termination detection depends on this, and an LLM could not
keep it; this code can. After max_notes notes it only ever says
"nothing", so every run ends, however the LLMs behave. ("Nothing" is
not a note: it does not count against max_notes.)

It waits for one thing at a time: its role, the board, or its alarm.
"""

# Fields of a role's reply that are not part of the note.
_NOT_THE_NOTE = ("send", "initial", "board", "last_note", "post", "to")


class Member:
    def __init__(self, name, initial="", polling_interval=2, max_notes=5):
        self.name = name
        self.initial = initial
        self.polling_interval = polling_interval
        self.max_notes = max_notes
        self.seen = 0        # the n of the last board this member read
        self.last_note = {}  # its own last note
        self.written = 0

    def __call__(self, item):
        if "post" in item:                       # its role's reply
            return self._role_replied(item)
        if item.get("type") == "wake_up":        # its alarm
            return [self._to_board("read")]
        if item.get("type") == "alarm_error":
            raise ValueError(f"{self.name}'s alarm: {item.get('error')}")
        if "notes" in item:                      # the board
            return self._board_read(item)
        if item.get("signal") == "start":        # the start, once
            return [self._ask_role([])]
        raise ValueError(f"{self.name} cannot tell what this message is: {sorted(item)}")

    def _role_replied(self, item):
        if item["post"] == "yes" and self.written < self.max_notes:
            note = {k: v for k, v in item.items() if k not in _NOT_THE_NOTE}
            self.last_note = note
            self.written += 1
            return [self._to_board("write", read=self.seen, **note), self._alarm()]
        return [self._nothing(self.seen), self._alarm()]

    def _board_read(self, item):
        if item.get("terminated"):
            return []                            # stop: no alarm, never woken again
        n, notes = item["n"], item["notes"]
        new = any(note["n"] > self.seen and note["by"] != self.name for note in notes)
        self.seen = n
        if new and self.written < self.max_notes:
            return [self._ask_role(notes)]
        return [self._nothing(n), self._alarm()]

    def _ask_role(self, notes):
        return {"send": "role", "initial": self.initial, "board": notes,
                "last_note": self.last_note}

    def _to_board(self, op, **fields):
        return {"send": "board", "op": op, "from": self.name, **fields}

    def _nothing(self, n):
        return self._to_board("nothing", read=n)

    def _alarm(self):
        return {"send": "alarm", "wake_me_in": self.polling_interval}
