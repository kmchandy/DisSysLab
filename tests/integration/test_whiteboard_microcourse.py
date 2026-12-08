"""The whiteboard micro-course agrees with the code.

course/microcourse_whiteboard.html quotes the gallery's meeting_room, one
illustration (a Python scheduler, in microcourse_offices/python_scheduler),
what `dsl check`, `dsl expand` and `dsl run` print, and a recorded run of
the cake room. Each test checks one kind of quotation against the thing it
quotes, so the page cannot drift from the release. Nothing here calls a
model: the planners are the scripted model, and the scheduler is Python.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
COURSE = REPO / "course"
GALLERY = REPO / "dissyslab" / "gallery"
ILLUSTRATION = Path(__file__).resolve().parent / "microcourse_offices" / "python_scheduler"
PAGE = "microcourse_whiteboard.html"


def page() -> str:
    return (COURSE / PAGE).read_text(encoding="utf-8")


def text(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment))


def quoted(heading: str) -> str:
    """The <pre> under a <div class="file"> that starts with heading."""
    found = re.findall(r'<div class="file">' + re.escape(heading) +
                       r'[^<]*(?:<span[^>]*>[^<]*</span>)?[^<]*</div>\s*<pre[^>]*>(.*?)</pre>',
                       page(), re.S)
    assert len(found) == 1, f"the page should quote {heading} once"
    return text(found[0])


def output_blocks() -> list[str]:
    return [text(b) for b in re.findall(r"<pre[^>]*>(.*?)</pre>", page(), re.S)]


def dsl(*args: str, cwd: Path, script: Path | None = None) -> str:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env["PYTHONPATH"] = os.pathsep.join([str(REPO)] + ([env["PYTHONPATH"]]
                                                       if env.get("PYTHONPATH") else []))
    if script is not None:
        env["DSL_BACKEND_MODULE"] = "tests.e2e.fake_model"
        env["DSL_FAKE_SCRIPT"] = str(script)
    done = subprocess.run(
        [sys.executable, "-c",
         "import sys; from dissyslab.cli import main; sys.exit(main(sys.argv[1:]))", *args],
        cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    return done.stdout + done.stderr


def same_lines(shown: str, real: str, what: str) -> None:
    lines = {ln.strip() for ln in real.splitlines()}
    for line in shown.splitlines():
        if line.strip():
            assert line.strip() in lines, f"the page shows {line.strip()!r}; {what} does not"


def meeting(tmp_path: Path, name: str = "meeting") -> Path:
    """A copy of the gallery's meeting_room, polling fast."""
    app = tmp_path / name
    shutil.copytree(GALLERY / "meeting_room", app, ignore=shutil.ignore_patterns("__pycache__"))
    wb = app / "whiteboard.md"
    wb.write_text(wb.read_text(encoding="utf-8").replace(
        'afternoons.")', 'afternoons.", polling_interval=0.2)').replace(
        'scheduler(initial="")', 'scheduler(initial="", polling_interval=0.2)'),
        encoding="utf-8")
    return app


# ── The page is linked, and its links go somewhere ─────────────────────────


def test_every_relative_link_resolves():
    for href in re.findall(r'href="([^"]+)"', page()):
        if re.match(r"(https?:|mailto:|#)", href):
            continue
        assert (COURSE / href.split("#")[0]).exists(), f"{PAGE} links to {href}"


# ── Files on the slides are the files ──────────────────────────────────────


def test_the_whiteboard_file_is_the_gallery_meeting_room():
    real = (GALLERY / "meeting_room" / "whiteboard.md").read_text(encoding="utf-8")
    shown = quoted("meeting_room/whiteboard.md")
    same_lines(shown, real, "meeting_room/whiteboard.md")
    assert shown.count("(initial=") == 4


def test_the_planner_role_is_the_gallery_role():
    real = (GALLERY / "meeting_room" / "roles" / "planner.md").read_text(encoding="utf-8")
    same_lines(quoted("roles/planner.md"), real, "roles/planner.md")


def test_the_python_scheduler_is_the_illustration_line_for_line():
    real = (ILLUSTRATION / "roles" / "scheduler.py").read_text(encoding="utf-8")
    shown = quoted("roles/scheduler.py")
    assert [ln.rstrip() for ln in shown.strip().splitlines()] == real.strip().splitlines()


def test_the_cake_room_run_is_the_recorded_run():
    real = (COURSE / "lab2" / "traces" / "2026-12-06" / "run2_show.txt").read_text(encoding="utf-8")
    flat = re.sub(r"\s+", " ", real)
    for line in quoted("python show.py").splitlines():
        for piece in line.split("..."):
            piece = re.sub(r"\s+", " ", piece).strip(" ,")
            if len(piece) > 3:
                assert piece in flat, f"the page shows {piece!r}; run 2 does not"


# ── What dsl prints ────────────────────────────────────────────────────────


def test_dsl_check_refuses_a_planner_without_post_as_the_slide_says(tmp_path):
    shown = next(b for b in output_blocks() if b.startswith("$ dsl check meet"))
    app = meeting(tmp_path, "meet")
    shutil.copy(GALLERY / "meeting_room" / "whiteboard.md", app / "whiteboard.md")
    role = app / "roles" / "planner.md"
    role.write_text(role.read_text(encoding="utf-8").replace(
        "out: post (yes | no), day", "out: day"), encoding="utf-8")
    printed = dsl("check", "meet", cwd=tmp_path)
    for line in shown.splitlines()[1:]:
        assert line.strip() in printed, printed


def test_a_contract_that_makes_no_sense_is_a_problem(tmp_path):
    app = meeting(tmp_path)
    role = app / "roles" / "planner.md"
    role.write_text(role.read_text(encoding="utf-8").replace(
        "note (text, at most 400 chars)", "note (text, at most 400 chars), score (10..1)"),
        encoding="utf-8")
    assert "problem" in dsl("check", ".", cwd=app)


def test_dsl_expand_prints_what_the_slide_shows(tmp_path):
    shown = next(b for b in output_blocks() if b.startswith("$ dsl expand"))
    app = tmp_path / "meet"
    shutil.copytree(GALLERY / "meeting_room", app)
    printed = dsl("expand", ".", cwd=app)
    for line in shown.splitlines()[1:]:
        if line.strip() and line.strip() != "...":
            assert line.rstrip() in printed.splitlines(), f"{line!r} not in\n{printed}"
    agents = re.findall(r"^    (\w+):", printed, re.M)
    assert len(agents) == 20, agents  # "Twenty agents in all"


def _planners_script(tmp_path: Path) -> Path:
    """Each planner writes once, naming Wednesday, with a field its out:
    does not declare; then it writes nothing."""
    script = tmp_path / "script.json"
    script.write_text(json.dumps([
        {"when": "You are one of three planners", "user_contains": '"last_note": {}',
         "reply": json.dumps({"post": "yes", "day": "wed", "note": "Wednesday works for me.",
                              "secret": "not declared"})},
        {"when": "You are one of three planners",
         "reply": json.dumps({"post": "no", "day": "wed", "note": ""})},
    ]), encoding="utf-8")
    return script


def test_the_python_scheduler_swaps_in_and_writes_the_day(tmp_path):
    app = meeting(tmp_path)
    (app / "roles" / "scheduler.md").unlink()
    shutil.copy(ILLUSTRATION / "roles" / "scheduler.py", app / "roles")
    printed = dsl("run", ".", cwd=app, script=_planners_script(tmp_path))
    report = [json.loads(ln) for ln in (app / "report.jsonl").read_text().splitlines()]
    notes = report[-1]["notes"]
    assert notes[-1]["by"] == "Sam" and notes[-1]["day"] == "wed", printed
    assert sum(1 for n in notes if n["by"] == "Sam") == 1
    # "A field the contract does not name is dropped, so it never reaches the board."
    assert all("secret" not in n for n in notes)


def test_a_reply_outside_the_contract_stops_the_run_as_the_slide_says(tmp_path):
    shown = next(b for b in output_blocks() if b.startswith("Stopped: meeting::SamRole"))
    app = meeting(tmp_path)
    (app / "roles" / "scheduler.md").unlink()
    code = (ILLUSTRATION / "roles" / "scheduler.py").read_text(encoding="utf-8")
    bad = code.replace('"day": day,', '"day": "sat",')
    assert bad != code
    (app / "roles" / "scheduler.py").write_text(bad, encoding="utf-8")
    printed = re.sub(r"\s+", " ", dsl("run", ".", cwd=app, script=_planners_script(tmp_path)))
    for line in shown.splitlines():
        assert re.sub(r"\s+", " ", line).strip() in printed, printed
    assert (app / "refused.jsonl").exists()
