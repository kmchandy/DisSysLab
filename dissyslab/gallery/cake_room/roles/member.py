"""
---
emits: one member of a whiteboard team: keeps its own state, reads the board when its alarm wakes it, and asks its own LLM what to write
kind: author
---
Arguments:
  name      -- this member's name, as the board knows it (e.g. "Pip");
  every     -- seconds between reads of the board (default 2);
  max_notes -- the most notes this member will ever write (default 5).

A member is a Python agent with its own state, its own alarm and its own
LLM agent (its "mind"). The mind is an ordinary English role: it gets
JSON and returns JSON, and remembers nothing. All the decisions about
time, reading and stopping are made here, in Python.

Every message it sends has "send": "board", "mind" or "alarm", so a
router after it (on "send") delivers it.

What it receives, and what it does:

- Its private information, once, at the start ({"evidence": ...}). If
  there is some, it asks its mind for a first note. If there is none (the
  judge), it says "nothing" about the empty board and sets its alarm.
- Its mind's reply (it has "post"). If "post" is "yes", and it has
  written fewer than max_notes notes, it writes the note on the board;
  otherwise it says "nothing". Either way it says which board it was
  about ("read"), then sets its alarm.
- A wake-up from its alarm: it reads the board.
- The board ({"notes": ...}). If the board has terminated, it stops: it
  sets no alarm, so nothing will wake it again. If another member has
  written a note it has not seen (and it may still write), it asks its
  mind, giving it everything: its information, the board, and its own
  last note. Otherwise it says "nothing" about this board and sets its
  alarm.

The promise. It asks its mind only when the board holds a note by
someone else that it has not seen. So after saying "nothing" about the
board after n writes, it writes again only once the board has changed.
The board's termination detection depends on this, and an LLM could not
keep it; this code can. After max_notes notes it only ever says
"nothing", so every run ends, however the minds behave.

It waits for one thing at a time: its mind, the board, or its alarm.
"""

# Fields of a mind's reply that are not part of the note.
_NOT_THE_NOTE = ("send", "evidence", "board", "belief", "post", "to")


class Member:
    def __init__(self, name, every=2, max_notes=5):
        self.name = name
        self.every = every
        self.max_notes = max_notes
        self.evidence = None
        self.seen = 0        # the n of the last board this member read
        self.belief = {}     # its own last note
        self.written = 0

    def __call__(self, item):
        if "post" in item:                       # its mind's reply
            return self._mind_replied(item)
        if item.get("type") == "wake_up":        # its alarm
            return [self._to_board("read")]
        if item.get("type") == "alarm_error":
            raise ValueError(f"{self.name}'s alarm: {item.get('error')}")
        if "notes" in item:                      # the board
            return self._board_read(item)
        if "evidence" in item:                   # its information, at the start
            self.evidence = item["evidence"]
            if self.evidence:
                return [self._ask_mind([])]
            return [self._nothing(0), self._alarm()]
        raise ValueError(f"{self.name} cannot tell what this message is: {sorted(item)}")

    def _mind_replied(self, item):
        if item["post"] == "yes" and self.written < self.max_notes:
            note = {k: v for k, v in item.items() if k not in _NOT_THE_NOTE}
            self.belief = note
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
            return [self._ask_mind(notes)]
        return [self._nothing(n), self._alarm()]

    def _ask_mind(self, notes):
        return {"send": "mind", "evidence": self.evidence or "", "board": notes,
                "belief": self.belief}

    def _to_board(self, op, **fields):
        return {"send": "board", "op": op, "from": self.name, **fields}

    def _nothing(self, n):
        return self._to_board("nothing", read=n)

    def _alarm(self):
        return {"send": "alarm", "wake_me_in": self.every}
