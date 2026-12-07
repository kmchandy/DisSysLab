"""Lab 2 (course/lab2.html) against the run it shows and the code it describes.

Step 2's example table is run 2 of course/lab2/traces/2026-12-06/: who
wrote each note, whom they suspected, and the marks show.py prints, all
computed from the trace. The facts the page states about the run and the
office are checked against the trace and the gallery's cake_room.
"""

from __future__ import annotations

import html
import inspect
import importlib.util
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PAGE = (REPO / "course" / "lab2.html").read_text(encoding="utf-8")
TRACES = REPO / "course" / "lab2" / "traces" / "2026-12-06"
CAKE = REPO / "dissyslab" / "gallery" / "cake_room"


def flat(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


TEXT = flat(PAGE)
RUN = json.loads((TRACES / "run2_report.jsonl").read_text(encoding="utf-8").splitlines()[-1])
NOTES = RUN["notes"]


def test_the_table_is_run_2():
    table = re.search(r'<table class="run">(.*?)</table>', PAGE, re.S).group(1)
    rows = [[flat(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
            for tr in re.findall(r"<tr>(.*?)</tr>", table, re.S)][1:]
    expected, last = [], {}
    for n in NOTES:
        marks = []
        if n["by"] in last and last[n["by"]] != n["suspect"]:
            marks.append("changes its mind")
        if n["read"] < n["n"] - 1:
            missed = list(range(n["read"] + 1, n["n"]))
            marks.append("stale read: " + (f"note {missed[0]}" if len(missed) == 1
                                           else f"notes {missed[0]}–{missed[-1]}"))
        last[n["by"]] = n["suspect"]
        expected.append([str(n["n"]), n["by"], n["suspect"], "; ".join(marks)])
    assert [[r[0], r[1], r[2], r[4]] for r in rows] == expected


def test_what_the_page_says_about_the_verdict():
    judy = [n for n in NOTES if n["by"] == "Judy"]
    assert len(judy) == 1 and judy[0]["suspect"] == "cal"
    assert f"Judy wrote it as note {judy[0]['n']}" in TEXT
    later = [n for n in NOTES if n["n"] > judy[0]["n"]]
    assert all(n["read"] < judy[0]["n"] and n["suspect"] == "cal" for n in later)
    assert not any(n["suspect"] == "cal" for n in NOTES if n["n"] < judy[0]["n"])
    assert f"notes {later[0]['n']} to {later[-1]['n']} were all written from the board " \
           f"as it was after note {later[0]['read']}" in TEXT


def test_the_trace_readme_has_the_runs_numbers():
    readme = (TRACES / "README.md").read_text(encoding="utf-8")
    assert "claude-haiku-5-5" in readme and "claude-haiku-5-5" in TEXT
    assert "It took about 17 seconds" in TEXT
    assert "| 2 | 7 | Quinn, Rae, Pip | 5 | cal | 12 |" in readme
    # The run's evidence is the example's: each member's initial value.
    from dissyslab.office.whiteboard import parse_whiteboard_file
    run = {line["to"]: line["evidence"] for line in map(
        json.loads, (TRACES / "evidence.jsonl").read_text(encoding="utf-8").splitlines())}
    assert run == {m.name: m.initial for m in parse_whiteboard_file(CAKE / "whiteboard.md")}


def test_the_settings_the_page_states():
    from dissyslab.office.whiteboard import SETTINGS

    spec = importlib.util.spec_from_file_location(
        "wb_member", REPO / "dissyslab" / "roles" / "whiteboard_member.py")
    member = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(member)
    params = inspect.signature(member.Member).parameters
    assert params["max_notes"].default == SETTINGS["max_notes"] == 5
    assert params["polling_interval"].default == SETTINGS["polling_interval"] == 2
    assert "(default 2)" in TEXT and "(default 5)" in TEXT and "the default is 5" in TEXT
    assert 'Pip: door_detective(initial="...", max_notes=5)' in TEXT


def test_the_whiteboard_md_on_the_page_parses_and_its_roles_are_the_examples():
    """Every whiteboard.md the page shows is one the parser accepts; the
    cake room's names the example's roles."""
    from dissyslab.office.whiteboard import parse_whiteboard_file, parse_whiteboard_text

    shown = [html.unescape(b) for b in re.findall(r"<pre>(members:.*?)</pre>", PAGE, re.S)]
    assert len(shown) == 2
    cake, planners = (parse_whiteboard_text(t) for t in shown)
    real = parse_whiteboard_file(CAKE / "whiteboard.md")
    assert [(m.name, m.role) for m in cake] == [(m.name, m.role) for m in real]
    assert [m.role for m in planners] == ["planner"] * 3 + ["scheduler"]


def test_the_role_contract_on_the_page_is_the_examples():
    """The in: line the page gives for a role is the one the example's roles have."""
    assert "in: initial, board, last_note" in PAGE
    for role in (CAKE / "roles").glob("*.md"):
        assert "\nin: initial, board, last_note\n" in role.read_text(encoding="utf-8"), role.name
