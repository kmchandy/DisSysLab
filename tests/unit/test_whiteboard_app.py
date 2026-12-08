"""whiteboard.md: the members of a whiteboard app, and the office it becomes.

The board and the member are tested in test_whiteboard.py. This tests the
translation: a whiteboard.md is read, every mistake in it is named with
its line, and it expands to the office a person would have written by
hand, which `dsl check` passes and `dsl expand` prints.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from dissyslab.office.check import check_office
from dissyslab.office.load import app_file, load_office
from dissyslab.office.syntax import OfficeSyntaxError, parse_office_text
from dissyslab.office.whiteboard import expand, office_text, parse_whiteboard_text

REPO = Path(__file__).resolve().parents[2]
CAKE = REPO / "dissyslab" / "gallery" / "cake_room"
VARIANTS = REPO / "course" / "class6" / "variants"  # Class 6's attacks on the cake room

TWO = """# Two planners.
members:
    Ana: planner(initial="free tue, wed", max_notes=3)
    Bo:  planner(initial="free wed, thu", polling_interval=0.5)
"""


def test_a_member_line_gives_name_role_initial_and_settings():
    ana, bo = parse_whiteboard_text(TWO)
    assert (ana.name, ana.role, ana.initial, ana.polling_interval, ana.max_notes, ana.line) == \
        ("Ana", "planner", "free tue, wed", 2, 3, 3)
    assert (bo.polling_interval, bo.max_notes) == (0.5, 5)


def test_the_expansion_is_the_office_written_by_hand():
    office = expand(parse_whiteboard_text(TWO))
    kinds = {d.name: d.kind for d in office.declarations}
    assert kinds == {
        "start": "starter", "report": "jsonl_recorder", "Board": "whiteboard", "Rex": "router",
        "Ana": "whiteboard_member", "AnaOut": "router", "AnaRole": "planner", "Ana_alarm": "alarm",
        "Bo": "whiteboard_member", "BoOut": "router", "BoRole": "planner", "Bo_alarm": "alarm",
    }
    wires = {str(c) for c in office.connections}
    assert {"Board -> Rex", "Rex.report -> report"} <= wires
    for x in ("Ana", "Bo"):
        assert {f"start -> {x}", f"{x} -> {x}Out", f"{x}Out.board -> Board",
                f"{x}Out.role -> {x}Role", f"{x}Role -> {x}", f"{x}Out.alarm -> {x}_alarm",
                f"{x}_alarm -> {x}", f"Rex.{x} -> {x}"} <= wires
    assert len(wires) == 2 + 8 * 2
    board = next(d for d in office.agents if d.name == "Board")
    assert board.args == {"members": ["Ana", "Bo"]}
    ana = next(d for d in office.agents if d.name == "Ana")
    assert ana.args == {"name": "Ana", "initial": "free tue, wed",
                        "polling_interval": 2, "max_notes": 3}
    assert ana.line == 3                      # problems point at the member's line


def test_what_dsl_expand_prints_parses_to_the_same_office():
    members = parse_whiteboard_text((CAKE / "whiteboard.md").read_text(encoding="utf-8"))
    printed = parse_office_text(office_text(members))
    office = expand(members)

    def shape(o):
        return ([(d.name, d.kind, d.args, d.section) for d in o.declarations],
                [str(c) for c in o.connections])

    assert shape(printed) == shape(office)


@pytest.mark.parametrize("text, says", [
    ("members:\n    A: m\n    A: m\n", "already a member, on line 2"),
    ("members:\n    Board: m\n", "uses for itself"),
    ("members:\n    A: m(colour=1)\n", "no setting 'colour'"),
    ("members:\n    A: m(polling_interval=0)\n", "polling_interval is a number"),
    ("members:\n    A: m(max_notes=0)\n", "max_notes is a whole number"),
    ("members:\n    A: m(initial=3)\n", "initial is text"),
    ("members:\n    A -> B\n", "no connections"),
    ("agents:\n    A: m\n", "one section, members:"),
    ("    A: m\n", "not under members:"),
    ("# nothing\n", "needs members:"),
    ("members:\n    Pip: m\n    PipOut: m\n", "'PipOut', and Pip has one already"),
    ("members:\n    PipOut: m\n    Pip: m\n", "'PipOut', and PipOut has one already"),
])
def test_every_mistake_is_named(text, says):
    with pytest.raises(OfficeSyntaxError, match=says):
        parse_whiteboard_text(text)


def test_the_cake_room_and_its_variants_check_clean(tmp_path):
    lab = tmp_path / "lab"
    shutil.copytree(CAKE, lab, ignore=shutil.ignore_patterns("__pycache__"))
    assert app_file(lab).name == "whiteboard.md"
    assert check_office(lab).problems == []
    for variant in sorted(VARIANTS.glob("*.md")):
        shutil.copyfile(variant, lab / "whiteboard.md")
        assert check_office(lab).problems == [], variant.name


def test_a_role_that_is_not_there_is_named_at_its_member(tmp_path):
    (tmp_path / "whiteboard.md").write_text("members:\n    A: nobody_wrote_me\n")
    [problem] = check_office(tmp_path).problems
    assert problem.startswith("line 2:") and "nobody_wrote_me" in problem


@pytest.mark.parametrize("front, says", [
    ("in: initial, board, last_note\nout: answer (a | b), note (text)", "does not return post"),
    ("in: initial, board, last_note", "has no out: line"),
    ("out: post (text), note (text)", "post without its values"),
    ("in: board, clue\nout: post (yes | no), note (text)", "expects clue"),
])
def test_a_member_role_must_take_what_the_member_sends_and_return_post(tmp_path, front, says):
    # Lab 2 review, 8 Dec: a role without post passed dsl check and the run never ended.
    from dissyslab.office.build import BuildError, build_office
    (tmp_path / "whiteboard.md").write_text("members:\n    Ana: guesser(initial=\"red\")\n")
    (tmp_path / "roles").mkdir()
    (tmp_path / "roles" / "guesser.md").write_text(f"---\n{front}\n---\nYou are Ana.\n")
    [problem] = check_office(tmp_path).problems
    assert problem.startswith("line 2:") and says in problem
    with pytest.raises(BuildError, match=says):   # dsl run refuses it too, before starting
        build_office(tmp_path)


def test_a_folder_is_an_office_or_a_whiteboard_app(tmp_path):
    with pytest.raises(FileNotFoundError, match="no office.md or whiteboard.md"):
        load_office(tmp_path)
    (tmp_path / "office.md").write_text("agents:\n    A: m\n")
    (tmp_path / "whiteboard.md").write_text("members:\n    A: m\n")
    with pytest.raises(ValueError, match="both office.md and whiteboard.md"):
        load_office(tmp_path)
    assert "both office.md and whiteboard.md" in check_office(tmp_path).problems[0]
