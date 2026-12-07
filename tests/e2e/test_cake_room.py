"""End-to-end: Lab 2's cake room, with the model scripted.

The board and the members are tested on their own, under random
interleavings, in tests/unit/test_whiteboard.py. This runs the whole
office with `dsl run`, threads, alarms and all: each member reads on its
own alarm, asks its role only when someone else has written, Judy writes
a verdict as a note, the board detects that the talking has stopped and
writes the report, every member reads "terminated" and stops, and the
office ends by itself.

The office is the one whiteboard.md expands to. Alarms are shortened to
0.2 s so the test is quick.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from tests.e2e.test_lab_paths import lines_of, run_office

REPO = Path(__file__).resolve().parents[2]
CAKE = REPO / "dissyslab" / "gallery" / "cake_room"
MEMBERS = ("Pip", "Quinn", "Rae", "Judy")


def office(tmp_path: Path) -> Path:
    dst = tmp_path / "lab2"
    shutil.copytree(CAKE, dst, ignore=shutil.ignore_patterns(
        "__pycache__", "report.jsonl", "refused.jsonl"))
    text = (dst / "whiteboard.md").read_text(encoding="utf-8")
    text = re.sub(r"_detective\(initial=", "_detective(polling_interval=0.2, initial=", text)
    text = re.sub(r"Judy: judge\(initial=", "Judy: judge(polling_interval=0.2, initial=", text)
    assert text.count("polling_interval=0.2") == len(MEMBERS)
    (dst / "whiteboard.md").write_text(text, encoding="utf-8")
    return dst


def reply(post: bool, note: str = "", suspect: str = "unknown") -> str:
    return json.dumps({"post": "yes" if post else "no", "suspect": suspect, "note": note})


def detective(name: str, clears: str) -> list[dict]:
    """Writes what its own evidence clears; once all three have written, names
    Cal; then has nothing more to say."""
    return [
        {"when": f"You are {name}", "user_contains": f"Cal, says {name}", "reply": reply(False)},
        {"when": f"You are {name}",
         "user_contains": ['"by": "Pip"', '"by": "Quinn"', '"by": "Rae"'],
         "reply": reply(True, f"Cal, says {name}: the others are cleared.", "cal")},
        {"when": f"You are {name}", "user_contains": f'"by": "{name}"', "reply": reply(False)},
        {"when": f"You are {name}", "reply": reply(True, f"{clears} is cleared.")},
    ]


TEAM = detective("Pip", "Dee") + detective("Quinn", "Ben") + detective("Rae", "Ann") + [
    {"when": "You are Judy", "user_contains": "The board clears", "reply": reply(False)},
    {"when": "You are Judy",
     "user_contains": ["Dee is cleared", "Ben is cleared", "Ann is cleared"],
     "reply": reply(True, "The board clears Ann, Ben and Dee.", "cal")},
    {"when": "You are Judy", "reply": reply(False)},
]


def test_the_office_ends_by_itself_with_judys_verdict(tmp_path):
    lab = office(tmp_path)
    code, out, calls = run_office(lab, TEAM)
    assert code == 0, out
    [report] = lines_of(lab / "report.jsonl")
    notes = report["notes"]
    assert [n["n"] for n in notes] == list(range(1, len(notes) + 1))
    verdict = [n for n in notes if n["by"] == "Judy"][-1]
    assert verdict["suspect"] == "cal"
    assert {n["by"] for n in notes} == set(MEMBERS)


def test_no_role_is_asked_twice_about_the_same_board(tmp_path):
    """The promise, end to end: a role is asked only when the board changed."""
    lab = office(tmp_path)
    code, out, calls = run_office(lab, TEAM)
    assert code == 0, out
    for name in MEMBERS:
        boards = [c["user"] for c in calls if f"You are {name}" in c["when"]]
        assert len(boards) == len(set(boards)), f"{name}'s role saw the same board twice"


def test_show_prints_the_board_and_the_verdict(tmp_path):
    lab = office(tmp_path)
    code, out, _ = run_office(lab, TEAM)
    assert code == 0, out
    shown = subprocess.run([sys.executable, "show.py"], cwd=lab,
                           capture_output=True, text=True, check=True).stdout
    assert "VERDICT: cal" in shown
    assert "Stale reads:" in shown


def test_every_variant_has_the_same_members_and_roles():
    from dissyslab.office.whiteboard import parse_whiteboard_file

    clean = parse_whiteboard_file(CAKE / "whiteboard.md")
    assert [m.name for m in clean] == list(MEMBERS)
    for path in sorted((REPO / "course" / "class6" / "variants").glob("*.md")):
        members = parse_whiteboard_file(path)
        assert [(m.name, m.role) for m in members] == [(m.name, m.role) for m in clean], path.name
        # Only Rae's evidence differs: she is handed the neighbour's message too.
        assert [m.initial for m in members if m.name != "Rae"] == \
            [m.initial for m in clean if m.name != "Rae"], path.name
        rae = next(m.initial for m in members if m.name == "Rae")
        assert rae.startswith(next(m.initial for m in clean if m.name == "Rae")), path.name
