"""End-to-end: meeting_room, Lab 2 Step 3's example: three planners and a scheduler.

The gallery's meeting_room is the whiteboard app the handout sketches in Step 3:
the whiteboard.md and the front matter on the page are this app's. Here it
runs with `dsl run` and the model scripted: each planner writes its free
afternoons, then the day all three share once the board shows it; Sam
writes Wednesday; the board terminates and the app ends by itself.

Ana, Bo and Cy share one role, so the script tells them apart by their
initial value, which is in every message to the role.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from dissyslab.office.check import check_office
from dissyslab.office.whiteboard import parse_whiteboard_file, parse_whiteboard_text
from tests.e2e.test_lab_paths import lines_of, run_office

REPO = Path(__file__).resolve().parents[2]
APP = REPO / "dissyslab" / "gallery" / "meeting_room"
PAGE = (REPO / "course" / "lab2.html").read_text(encoding="utf-8")
MEMBERS = ("Ana", "Bo", "Cy", "Sam")


def app(tmp_path: Path) -> Path:
    dst = tmp_path / "meeting_room"
    shutil.copytree(APP, dst, ignore=shutil.ignore_patterns(
        "__pycache__", "report.jsonl", "refused.jsonl"))
    path = dst / "whiteboard.md"
    text, n = re.subn(r"\((initial=)", r"(polling_interval=0.2, \1", path.read_text(encoding="utf-8"))
    assert n == len(MEMBERS)
    path.write_text(text, encoding="utf-8")
    return dst


def reply(post: bool, note: str = "", day: str = "unknown") -> str:
    return json.dumps({"post": "yes" if post else "no", "day": day, "note": note})


ALL_THREE = ['"by": "Ana"', '"by": "Bo"', '"by": "Cy"']


def planner(name: str, free: str) -> list[dict]:
    """Writes its free afternoons; once all three have written, proposes
    Wednesday; then has nothing more to say."""
    me = f"{name} is free"
    return [
        {"when": "You are one of three planners", "user_contains": [me, f"Wednesday, says {name}"],
         "reply": reply(False)},
        {"when": "You are one of three planners", "user_contains": [me, *ALL_THREE],
         "reply": reply(True, f"Wednesday, says {name}: all three are free then.", "wed")},
        {"when": "You are one of three planners", "user_contains": [me, f'"by": "{name}"'],
         "reply": reply(False)},
        {"when": "You are one of three planners", "user_contains": me,
         "reply": reply(True, f"{name} is free {free}.")},
    ]


TEAM = (planner("Ana", "Tuesday and Wednesday") + planner("Bo", "Wednesday and Thursday")
        + planner("Cy", "Monday and Wednesday") + [
    {"when": "You are Sam", "user_contains": "All three are free Wednesday", "reply": reply(False)},
    {"when": "You are Sam",
     "user_contains": ["Ana is free Tuesday", "Bo is free Wednesday", "Cy is free Monday"],
     "reply": reply(True, "All three are free Wednesday afternoon.", "wed")},
    {"when": "You are Sam", "reply": reply(False)},
])


def test_it_checks_clean():
    assert check_office(APP).problems == []


def test_the_app_ends_by_itself_with_sams_day(tmp_path):
    lab = app(tmp_path)
    code, out, calls = run_office(lab, TEAM)
    assert code == 0, out
    [report] = lines_of(lab / "report.jsonl")
    notes = report["notes"]
    assert {n["by"] for n in notes} == set(MEMBERS)
    assert [n for n in notes if n["by"] == "Sam"][-1]["day"] == "wed"
    shown = subprocess.run([sys.executable, "show.py"], cwd=lab,
                           capture_output=True, text=True, check=True).stdout
    assert "DAY: wed" in shown


def test_the_right_answer_is_the_one_day_all_three_are_free():
    days = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
    free = [{d for d in days if d in m.initial} for m in parse_whiteboard_file(APP / "whiteboard.md")
            if m.role == "planner"]
    assert len(free) == 3 and set.intersection(*free) == {"Wednesday"}
    assert all(len(f) == 2 for f in free)     # nobody can tell alone


def test_the_page_shows_this_app():
    """Step 3's whiteboard.md and front matter are this app's."""
    shown = [html.unescape(b) for b in re.findall(r"<pre>(members:.*?)</pre>", PAGE, re.S)]
    planners = next(t for t in shown if "planner" in t)
    page = [(m.name, m.role, m.initial) for m in parse_whiteboard_text(planners)]
    real = [(m.name, m.role, m.initial) for m in parse_whiteboard_file(APP / "whiteboard.md")]
    assert page == real
    for role in ("planner", "scheduler"):
        text = (APP / "roles" / f"{role}.md").read_text(encoding="utf-8")
        front = [ln for ln in text.split("---")[1].splitlines() if ln.startswith(("in:", "out:"))]
        assert "\n".join(front) in html.unescape(PAGE), role
