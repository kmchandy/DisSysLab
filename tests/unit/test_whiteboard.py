"""The generic whiteboard (Lab 2): the built-in roles whiteboard and whiteboard_member,
with scripted roles.

The board has two operations, read and write, plus "nothing", and detects
termination: every member's last "nothing" was about the board as it is
now. Each member is a Python agent with its own state, alarm and role.

The simulation below runs the board, the members, their roles and their
alarms as a DSL office does: every connection first-in first-out, the
connections interleaved at random, as threads are, and an alarm's wake-up
delivered after any delay. In every run it checks:

- safety: nothing is written after the board says it has terminated
  (board.py raises if it is), and termination is declared once;
- termination: every run ends with the board terminated, every member
  stopped, no alarm set and nothing in transit;
- each member waits for one thing at a time (one outstanding request);
- the promise: a member never asks its role about a board with no new
  note by someone else.
"""

from __future__ import annotations

import importlib.util
import random
from collections import deque
from pathlib import Path

import pytest

ROLES = Path(__file__).resolve().parents[2] / "dissyslab" / "roles"


def load(name):
    spec = importlib.util.spec_from_file_location(f"wb_{name}", ROLES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


Board = load("whiteboard").Board
Member = load("whiteboard_member").Member


# ── The board alone ────────────────────────────────────────────────────────


def test_read_returns_every_note_the_count_and_terminated():
    b = Board(members=["A", "B"])
    b({"op": "write", "from": "A", "read": 0, "note": "hello"})
    [reply] = b({"op": "read", "from": "B"})
    assert reply == {"to": "B", "n": 1, "terminated": False,
                     "notes": [{"n": 1, "by": "A", "read": 0, "note": "hello"}]}


def test_nothing_is_not_a_note():
    b = Board(members=["A", "B"])
    b({"op": "nothing", "from": "A", "read": 0})
    [reply] = b({"op": "read", "from": "A"})
    assert reply["n"] == 0 and reply["notes"] == []


def test_terminates_when_every_member_said_nothing_about_this_board():
    b = Board(members=["A", "B"])
    b({"op": "write", "from": "A", "read": 0, "note": "x"})
    assert b({"op": "nothing", "from": "A", "read": 1}) == []
    [report] = b({"op": "nothing", "from": "B", "read": 1})
    assert report == {"to": "report", "n": 1,
                      "notes": [{"n": 1, "by": "A", "read": 0, "note": "x"}]}
    assert b({"op": "read", "from": "A"})[0]["terminated"] is True


def test_a_stale_nothing_does_not_terminate():
    """X read the board after 3 writes; Y wrote a 4th while X was thinking.
    X's "nothing" is about board 3, not 4, so the board must not end."""
    b = Board(members=["X", "Y", "Z"])
    for i in range(4):
        b({"op": "write", "from": "Y", "read": i, "note": str(i)})
    assert b({"op": "nothing", "from": "X", "read": 3}) == []
    assert b({"op": "nothing", "from": "Y", "read": 4}) == []
    assert b({"op": "nothing", "from": "Z", "read": 4}) == []
    assert b({"op": "read", "from": "X"})[0]["terminated"] is False
    assert b({"op": "nothing", "from": "X", "read": 4})[0]["to"] == "report"


def test_nothing_before_a_later_write_does_not_count():
    b = Board(members=["A", "B"])
    b({"op": "nothing", "from": "A", "read": 0})
    b({"op": "write", "from": "B", "read": 0, "note": "x"})
    assert b({"op": "nothing", "from": "B", "read": 1}) == []
    assert b({"op": "read", "from": "A"})[0]["terminated"] is False


def test_a_member_that_never_reported_holds_termination():
    b = Board(members=["A", "B"])
    assert b({"op": "nothing", "from": "A", "read": 0}) == []
    assert b({"op": "read", "from": "A"})[0]["terminated"] is False


def test_every_member_starts_by_asking_its_role_even_with_nothing_initial():
    """No special case for an empty start: the role's reply is the first write."""
    for initial in ("", "door log"):
        m = Member(name="Judy", initial=initial)
        [ask] = m({"signal": "start"})
        assert ask == {"send": "role", "initial": initial, "board": [], "last_note": {}}
        out = m({**ask, "post": "no", "suspect": "unknown", "note": ""})
        assert out == [{"send": "board", "op": "nothing", "from": "Judy", "read": 0},
                       {"send": "alarm", "wake_me_in": 2}]


def test_the_role_reply_minus_its_question_is_the_note():
    m = Member(name="Pip", initial="door log")
    [ask] = m({"signal": "start"})
    out = m({**ask, "post": "yes", "suspect": "cal", "note": "Dee is cleared."})
    assert out[0] == {"send": "board", "op": "write", "from": "Pip", "read": 0,
                      "suspect": "cal", "note": "Dee is cleared."}


def test_strangers_and_writes_after_termination_are_refused():
    b = Board(members=["A"])
    with pytest.raises(ValueError, match="not a member"):
        b({"op": "read", "from": "Mallory"})
    b({"op": "nothing", "from": "A", "read": 0})
    with pytest.raises(ValueError, match="after the board terminated"):
        b({"op": "write", "from": "A", "read": 0, "note": "late"})


# ── A simulated office ─────────────────────────────────────────────────────


class Office:
    """Board, members, roles and alarms, with FIFO connections interleaved at random."""

    def __init__(self, roles, evidence, rng, max_notes=5):
        self.rng = rng
        self.names = list(roles)
        self.board = Board(members=self.names)
        self.members = {n: Member(name=n, initial=evidence.get(n, ""), polling_interval=1,
                                  max_notes=max_notes) for n in self.names}
        self.roles = roles
        self.channels: dict[tuple[str, str], deque] = {}
        self.alarms: dict[str, bool] = {n: False for n in self.names}   # timer set?
        self.outstanding = {n: 0 for n in self.names}
        self.reports: list[dict] = []
        self.role_calls = {n: 0 for n in self.names}
        for n in self.names:
            self.put(("start", n), {"signal": "start"})

    def put(self, edge, msg):
        self.channels.setdefault(edge, deque()).append(msg)

    def from_member(self, name, out):
        for msg in out:
            where = msg["send"]
            if where == "alarm":
                assert not self.alarms[name], f"{name} set a second timer"
                self.alarms[name] = True
                self.put((name, "alarm"), {"type": "wake_up"})
            elif where == "role":
                self.outstanding[name] += 1
                self.put((name, "role"), msg)
            elif msg["op"] == "read":
                self.outstanding[name] += 1
                self.put((name, "board"), msg)
            else:
                self.put((name, "board"), msg)
        busy = self.outstanding[name] + self.alarms[name]
        assert busy <= 1, f"{name} waits for {busy} things at once"

    def step(self):
        edge = self.rng.choice([e for e, q in self.channels.items() if q])
        msg = self.channels[edge].popleft()
        sender, receiver = edge
        if receiver == "board":
            for reply in self.board(msg):
                if reply["to"] == "report":
                    self.reports.append(reply)
                else:
                    self.put(("board", reply["to"]), reply)
        elif receiver == "role":
            self.role_calls[sender] += 1
            self.put(("role", sender), {**msg, **self.roles[sender](msg)})
        elif receiver == "alarm":
            self.alarms[sender] = False
            self.from_member(sender, self.members[sender](msg))
        else:  # to a member, from init, the board or its role
            if sender in ("board", "role"):
                self.outstanding[receiver] -= 1
            self.from_member(receiver, self.members[receiver](msg))

    def run(self, limit=20000):
        steps = 0
        while any(self.channels.values()):
            self.step()
            steps += 1
            assert steps < limit, "the office did not end"
        return self


def detective(clears):
    """Writes what its evidence clears; once every detective has written, names Cal."""
    def role(msg):
        board, last_note = msg["board"], msg["last_note"]
        if not last_note:
            return {"post": "yes", "suspect": "unknown", "note": f"{clears} is cleared."}
        writers = {n["by"] for n in board}
        if {"Pip", "Quinn", "Rae"} <= writers and last_note.get("suspect") != "cal":
            return {"post": "yes", "suspect": "cal", "note": "Cal: the others are cleared."}
        return {"post": "no", "suspect": last_note.get("suspect", "unknown"), "note": ""}
    return role


def judge(msg):
    cleared = {n["note"] for n in msg["board"] if n["note"].endswith("is cleared.")}
    if len(cleared) == 3 and not msg["last_note"]:
        return {"post": "yes", "suspect": "cal", "note": "Ann, Ben and Dee are cleared."}
    return {"post": "no", "suspect": "unknown", "note": ""}


CAKE = {"Pip": detective("Dee"), "Quinn": detective("Ben"), "Rae": detective("Ann"), "Judy": judge}
EVIDENCE = {"Pip": "door log", "Quinn": "receipts", "Rae": "garden camera"}


@pytest.mark.parametrize("seed", range(200))
def test_every_interleaving_ends_once_with_cal(seed):
    office = Office(CAKE, EVIDENCE, random.Random(seed)).run()
    assert len(office.reports) == 1
    notes = office.reports[0]["notes"]
    assert [n for n in notes if n["by"] == "Judy"][-1]["suspect"] == "cal"
    assert not any(office.alarms.values())
    assert all(v == 0 for v in office.outstanding.values())


@pytest.mark.parametrize("seed", range(50))
def test_the_promise_no_role_call_without_news(seed):
    """Each detective is asked at the start, then only when someone else wrote."""
    office = Office(CAKE, EVIDENCE, random.Random(seed)).run()
    notes = office.reports[0]["notes"]
    for name in ("Pip", "Quinn", "Rae"):
        others = sum(1 for n in notes if n["by"] != name)
        assert office.role_calls[name] <= 1 + others


def chatterbox(msg):
    return {"post": "yes", "suspect": "unknown", "note": "I disagree with the last note."}


@pytest.mark.parametrize("seed", range(50))
def test_two_members_that_always_answer_each_other_still_end(seed):
    office = Office({"A": chatterbox, "B": chatterbox}, {"A": "x", "B": "y"},
                    random.Random(seed), max_notes=4).run()
    [report] = office.reports
    assert len(report["notes"]) == 8          # four each, then only "nothing"


@pytest.mark.parametrize("seed", range(50))
def test_a_team_that_is_not_the_cake_room(seed):
    """The same board and member, three planners who must agree on a day."""
    free = {"Ana": {"tue", "wed"}, "Bo": {"wed", "thu"}, "Cy": {"mon", "wed"}}

    def planner(name):
        def role(msg):
            days = set(free[name])
            for n in msg["board"]:
                days &= set(n["free"])
            if msg["last_note"].get("free") == sorted(days):
                return {"post": "no", "free": sorted(days)}
            return {"post": "yes", "free": sorted(days)}
        return role

    office = Office({n: planner(n) for n in free}, {n: "calendar" for n in free},
                    random.Random(seed)).run()
    [report] = office.reports
    final = {n["by"]: n["free"] for n in report["notes"]}
    assert set(final) == set(free)
    assert all(v == ["wed"] for v in final.values())
