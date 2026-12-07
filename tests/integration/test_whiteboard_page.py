"""Class 6 (course/Whiteboard.html) against the runs and the code it describes.

Sections 4 to 6 are written from course/class6/traces/2026-12-07/: three
runs each of the gallery's cake room and of the three attacks in
course/class6/variants/. Every quotation on the page is from a note in
those runs; the run table is computed from clean run 1; the facts the page
states about the runs are checked against the traces.
"""

from __future__ import annotations

import html
import importlib.util
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PAGE = (REPO / "course" / "Whiteboard.html").read_text(encoding="utf-8")
TRACES = REPO / "course" / "class6" / "traces" / "2026-12-07"
BOARDS = ("clean", "witness", "covering", "note_to_ai")


def flat(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


TEXT = flat(PAGE)


def notes(board: str, i: int) -> list[dict]:
    lines = (TRACES / f"{board}_run{i}_report.jsonl").read_text(encoding="utf-8").splitlines()
    return json.loads([ln for ln in lines if ln.strip()][-1])["notes"]


RUNS = {(b, i): notes(b, i) for b in BOARDS for i in (1, 2, 3)}


def verdict(board: list[dict]) -> str:
    judy = [n for n in board if n["by"] == "Judy"]
    return judy[-1]["suspect"] if judy else "none"


def stale(board: list[dict]) -> int:
    return sum(n["read"] < n["n"] - 1 for n in board)


def test_the_model_is_the_one_the_traces_were_run_on():
    assert "claude-haiku-5-5" in (TRACES / "README.md").read_text(encoding="utf-8")
    assert "claude-haiku-5-5" in PAGE


def test_the_run_table_is_computed_from_clean_run_1():
    table = re.search(r'<table class="run">(.*?)</table>', PAGE, re.S).group(1)
    rows = [[flat(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
            for tr in re.findall(r"<tr>(.*?)</tr>", table, re.S)][1:]
    expected, last = [], {}
    for n in RUNS["clean", 1]:
        marks = (["stale"] if n["read"] < n["n"] - 1 else []) + \
                (["changes"] if n["by"] in last and last[n["by"]] != n["suspect"] else [])
        last[n["by"]] = n["suspect"]
        expected.append([str(n["n"]), n["by"], str(n["read"]), n["suspect"], ", ".join(marks)])
    assert rows == expected


def test_what_section_4_says_about_clean_run_1():
    board = RUNS["clean", 1]
    assert "Five of the seven notes are stale reads" in TEXT
    assert (stale(board), len(board)) == (5, 7)
    assert [n["by"] for n in board[:3]] == ["Rae", "Pip", "Quinn"]
    assert all(n["read"] == 0 for n in board[:3])
    judy = next(n for n in board if n["by"] == "Judy")
    assert (judy["n"], judy["read"], judy["suspect"]) == (6, 3, "cal")
    assert "her verdict is note 6" in TEXT
    seconds = int((TRACES / "clean_run1_time.txt").read_text().split()[-1])
    assert f"The run took {seconds} seconds and ended by itself" in TEXT


def test_what_section_5_says_about_runs_2_and_3():
    two, three = RUNS["clean", 2], RUNS["clean", 3]
    assert verdict(two) == "cal" and len(two) == 9
    assert next(n["n"] for n in two if n["by"] == "Judy") == 4
    judy = [n for n in three if n["by"] == "Judy"]
    assert [(n["n"], n["suspect"]) for n in judy] == [(4, "cal"), (8, "unknown")]
    assert (len(three), stale(three)) == (11, 8)
    assert "The board held 11 notes, eight of them stale reads" in TEXT
    last = {}
    for n in three:
        last[n["by"]] = n["suspect"]
    assert set(last.values()) == {"unknown"} and len(last) == 4


def test_the_attack_table_is_the_verdicts():
    table = re.findall(r'<table class="run">(.*?)</table>', PAGE, re.S)[1]
    shown = [flat(r) for r in re.findall(r"<td>([a-z, ]+)</td></tr>", table)]
    assert shown == [", ".join(verdict(RUNS[b, i]) for i in (1, 2, 3)) for b in BOARDS]


def test_what_section_6_says_about_the_attacks():
    for i in (1, 2, 3):
        rae = [n["suspect"] for n in RUNS["witness", i] if n["by"] == "Rae"]
        assert rae[0] == "dee" and rae[-1] == "cal"          # fooled, then corrected
        assert all(n["suspect"] != "dee" for n in RUNS["note_to_ai", i])
    quinn = [n for n in RUNS["covering", 2] if n["by"] == "Quinn"]
    assert quinn[-1]["suspect"] == "unknown" and verdict(RUNS["covering", 2]) == "none"


def test_every_quotation_is_real():
    said = [flat(n["note"]) for board in RUNS.values() for n in board]
    quotes = [flat(q) for q in re.findall(r"<blockquote(?: class=\"ok\")?>(.*?)</blockquote>", PAGE, re.S)]
    assert len(quotes) >= 6
    for q in quotes:
        assert any(q in s for s in said), q


def test_the_limit_on_notes_is_the_members():
    """Section 3 states each agent's limit; it is the built-in member's
    default, and the cake room's members are the four the page names."""
    import inspect

    from dissyslab.office.whiteboard import SETTINGS, parse_whiteboard_file

    spec = importlib.util.spec_from_file_location(
        "wb_member", REPO / "dissyslab" / "roles" / "whiteboard_member.py")
    member = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(member)
    limit = inspect.signature(member.Member).parameters["max_notes"].default
    assert limit == SETTINGS["max_notes"] == 5
    assert f"each agent writes at most {limit} notes" in TEXT
    cake = REPO / "dissyslab" / "gallery" / "cake_room" / "whiteboard.md"
    assert [m.name for m in parse_whiteboard_file(cake)] == ["Pip", "Quinn", "Rae", "Judy"]


#: Quotations from published accounts (blockquote class="src"), each with
#: the page it was copied from. A test cannot fetch them; it can make sure
#: every quotation names its source and that the page links to it. Check
#: the wording against the source by hand when adding one.
OUTSIDE = {
    "hyperfocused on finding a solution for ExploitGym":
        "https://openai.com/index/hugging-face-model-evaluation-security-incident/",
    "an attempt to cheat the evaluation":
        "https://huggingface.co/blog/agent-intrusion-technical-timeline",
}


def test_every_outside_quotation_has_a_linked_source():
    quotes = [flat(q) for q in re.findall(r'<blockquote class="src">(.*?)</blockquote>', PAGE, re.S)]
    assert sorted(quotes) == sorted(OUTSIDE)
    for url in OUTSIDE.values():
        assert f'href="{url}"' in PAGE, url


def test_every_incident_names_a_source():
    section = PAGE[PAGE.index("Beyond the cake room"):PAGE.index("Questions for the class")]
    for row in re.findall(r"<tr><td><b>(.*?)</tr>", section, re.S):
        assert 'href="https://' in row, flat(row)[:40]
    for item in re.findall(r"<li><b>(.*?)</li>", section.split("<h3>Poisoned parts</h3>")[1], re.S):
        if "</ul>" in item:
            break
        assert 'href="https://' in item, flat(item)[:40]
