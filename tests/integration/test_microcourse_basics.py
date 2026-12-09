"""What the network micro-course claims, checked against the code.

course/microcourse.html's quotations of files and output are checked in
test_course_pages.py. This file checks its claims: that the arrow forms
are interchangeable, that a duplicated arrow delivers twice, that the
offices it tells students to make pass `dsl check`, that the clerk's step
line prints what the screen shows, and that the gallery screen lists the
gallery. Nothing here calls a model.
"""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
COURSE = REPO / "course"
GALLERY = REPO / "dissyslab" / "gallery"
ILLUSTRATIONS = Path(__file__).resolve().parent / "microcourse_offices"


def page() -> str:
    return (COURSE / "microcourse.html").read_text(encoding="utf-8")


def text(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment))


def dsl(*args: str, cwd: Path) -> str:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env["PYTHONPATH"] = os.pathsep.join([str(REPO)] + ([env["PYTHONPATH"]]
                                                       if env.get("PYTHONPATH") else []))
    done = subprocess.run(
        [sys.executable, "-c",
         "import sys; from dissyslab.cli import main; sys.exit(main(sys.argv[1:]))", *args],
        cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    return done.stdout + done.stderr


def copy(name: str, to: Path) -> Path:
    shutil.copytree(GALLERY / name, to, ignore=shutil.ignore_patterns("__pycache__"))
    return to


def edit(path: Path, old: str, new: str) -> None:
    source = path.read_text(encoding="utf-8")
    assert old in source, old
    path.write_text(source.replace(old, new), encoding="utf-8")


def arrows(printed: str) -> list[str]:
    return printed.split("arrows:", 1)[1].split("A drawing:", 1)[0].split()


def test_one_arrow_per_line_builds_the_same_network(tmp_path):
    chained = copy("org_news_filter", tmp_path / "chained")
    split = copy("org_news_filter", tmp_path / "split")
    edit(split / "office.md", "    al_jazeera, bbc_world -> Felix -> Rex\n",
         "    al_jazeera -> Felix\n    bbc_world -> Felix\n    Felix -> Rex\n")
    assert arrows(dsl("draw", ".", cwd=chained)) == arrows(dsl("draw", ".", cwd=split))


def test_fan_out_is_the_same_as_one_arrow_each(tmp_path):
    together = copy("returns_desk", tmp_path / "together")
    apart = copy("returns_desk", tmp_path / "apart")
    edit(apart / "office.md", "    Rex.approve -> jsonl_recorder, console_printer, Gate.done\n",
         "    Rex.approve -> jsonl_recorder\n    Rex.approve -> console_printer\n"
         "    Rex.approve -> Gate.done\n")
    assert arrows(dsl("draw", ".", cwd=together)) == arrows(dsl("draw", ".", cwd=apart))


def test_an_arrow_written_twice_delivers_twice(tmp_path):
    """The screen warns about this; if it ever changes, change the warning."""
    assert "every message goes along it twice" in text(page())
    desk = copy("returns_desk", tmp_path / "desk")
    once = dsl("run", ".", cwd=desk)
    edit(desk / "office.md", "    Rex.approve -> jsonl_recorder, console_printer, Gate.done\n",
         "    Rex.approve -> jsonl_recorder, console_printer, Gate.done\n"
         "    Rex.approve -> console_printer\n")
    twice = dsl("run", ".", cwd=desk)
    assert "dsl check</code> notes it" in page()
    assert "Rex.approve -> console_printer is written on line" in dsl("check", ".", cwd=desk)

    def printed(out: str) -> int:
        return int(re.search(r"console_printer\s+sent\s+\d+\s+received\s+(\d+)", out).group(1))

    approved = printed(once) - 2  # the two escalated tickets reach the printer once
    assert printed(twice) == printed(once) + approved


def test_the_offices_the_role_screens_describe_check_clean(tmp_path):
    tess = copy("org_news_filter", tmp_path / "tess")
    edit(tess / "office.md", '    Rex: router(on="on_topic")\n',
         '    Rex: router(on="on_topic")\n    Tess: topic_tagger\n')
    edit(tess / "office.md", "    Rex.yes -> console_printer", "    Rex.yes -> Tess -> console_printer")
    assert "no problems found" in dsl("check", ".", cwd=tess)

    sol = copy("org_news_filter", tmp_path / "sol")
    shutil.copy(ILLUSTRATIONS / "sports_filter" / "roles" / "sports_filter.md", sol / "roles")
    edit(sol / "office.md", "    Felix: topic_filter\n", "    Felix: topic_filter\n    Sol: sports_filter\n")
    edit(sol / "office.md", "    Rex.yes -> console_printer", "    Rex.yes -> Sol -> console_printer")
    assert "no problems found" in dsl("check", ".", cwd=sol)
    for line in ("Tess: topic_tagger", "Rex.yes -> Tess -> console_printer",
                 "Sol: sports_filter", "Rex.yes -> Sol -> console_printer"):
        assert line in text(page()), line


def test_dsl_show_prints_a_shipped_role():
    assert "topic_tagger" in dsl("show", "topic_tagger", cwd=REPO)
    assert "dsl show topic_tagger" in text(page())


def test_the_clerks_step_line_prints_what_the_screen_shows():
    shown = re.search(r'&gt;&gt;&gt; (step\(.*?\))\n(.*?)</pre>', page(), re.S)
    assert shown, "the Python agent screen should show a step line"
    call, answer = html.unescape(shown.group(1)), html.unescape(shown.group(2)).strip()
    done = subprocess.run([sys.executable, "-c", f"from clerk import step; print({call})"],
                          cwd=GALLERY / "returns_desk" / "roles", capture_output=True, text=True)
    assert done.stdout.strip() == answer, done.stderr


def test_the_gallery_screen_names_every_gallery_office():
    from dissyslab.office.load import is_app
    start = page().index("<!-- the gallery -->")
    screen = page()[start:page().index("</section>", start)]
    named = set(re.findall(r"<code>(\w+)</code>", screen))
    shipped = {p.name for p in GALLERY.iterdir() if is_app(p)}
    assert shipped <= named, shipped - named


def test_the_contracts_pages_out_if_claim_holds():
    """microcourse_contracts.html: 'A reply that says finish with no
    final_answer is refused.'"""
    from dissyslab.agents.reply import Accepted, check_author_reply
    from dissyslab.office.frontmatter import read_front_matter

    claim = "A reply that says <code>finish</code> with no <code>final_answer</code> is refused."
    assert claim in (COURSE / "microcourse_contracts.html").read_text(encoding="utf-8")
    fm = read_front_matter(GALLERY / "debate" / "roles" / "referee.py")
    reply = {"next": "finish", "problem_id": "p", "problem": "x", "history": []}
    assert not isinstance(check_author_reply([reply], fm), Accepted)
    done = dict(reply, final_answer="1", agreement="high", rounds_used=1)
    assert isinstance(check_author_reply([done], fm), Accepted)


# ── "Everything a contract can say" (microcourse_contracts.html) ──────────


def _every_form_screen() -> str:
    page = (COURSE / "microcourse_contracts.html").read_text(encoding="utf-8")
    start = page.index('id="every-form"')
    return page[start:page.index("</section>", start)]


#: Each form the screen says a contract can hold, and what it must parse to:
#: (values, type, low, high, max_chars). Kept equal to the screen's list, so
#: a form added to the page without a line here fails, and so does one
#: the parser stops reading as the screen says.
_FORMS = {
    "verdict (publish | revise)": (("publish", "revise"), None, None, None, None),
    "verdict (yes)": (("yes",), None, None, None, None),
    "price (number)": ((), "number", None, None, None),
    "count (integer)": ((), "integer", None, None, None),
    "score (0..10)": ((), "number", 0, 10, None),
    "temp (<= 40)": ((), "number", None, 40, None),
    "price (number, >= 0)": ((), "number", 0, None, None),
    "amount (integer, 1..1000)": ((), "integer", 1, 1000, None),
    "reply (text)": ((), "text", None, None, None),
    "reply (text, at most 600 chars)": ((), "text", None, None, 600),
    "ticket_id": ((), None, None, None, None),
}


def _parse(form: str):
    from dissyslab.office.frontmatter import parse_front_matter
    (field,) = parse_front_matter(f"---\nout: {form}\n---\n").outputs
    return field


def test_every_form_on_the_contracts_screen_means_what_it_says():
    screen = _every_form_screen()
    table = screen[:screen.index("You cannot write")]
    written = {html.unescape(c) for c in re.findall(r"<code>([^<]+)</code>", table)
               if "(" in c or c == "ticket_id"}
    assert written == set(_FORMS), written ^ set(_FORMS)
    for form, (values, type_, low, high, max_chars) in _FORMS.items():
        f = _parse(form)
        assert (f.values, f.type, f.low, f.high, f.max_chars) == (
            values, type_, low, high, max_chars), form


def test_what_the_contracts_screen_says_you_cannot_write_is_refused():
    import pytest
    from dissyslab.office.frontmatter import FrontMatterError

    screen = _every_form_screen()
    refused = [html.unescape(c) for c in re.findall(r'<code class="no">([^<]+)</code>', screen)]
    assert len(refused) == 4
    for form in refused:
        with pytest.raises(FrontMatterError):
            _parse(form)
    # and what the screen says to write instead is read
    for form in ("amount (1..1000)", "amount (integer, >= 1)"):
        assert form in html.unescape(screen)
        _parse(form)


def test_the_contracts_screens_claims_about_values_hold():
    """'Approve is not approve'; 'The text "62400" is not one; nor are true,
    NaN or Infinity'; 'a missing one is a refusal'."""
    from dissyslab.agents.reply import Accepted, check_annotator_reply, check_incoming
    from dissyslab.office.frontmatter import parse_front_matter

    fm = parse_front_matter("---\nin: price (number)\nout: verdict (approve | escalate)\n---\n")
    assert not isinstance(check_annotator_reply('{"verdict": "Approve"}', fm, {}), Accepted)
    assert isinstance(check_annotator_reply('{"verdict": "approve"}', fm, {}), Accepted)
    assert not isinstance(check_annotator_reply("{}", fm, {}), Accepted)
    for bad in ("62400", True, float("nan"), float("inf")):
        assert check_incoming({"price": bad}, fm) is not None, bad
    assert check_incoming({}, fm) is not None
    assert check_incoming({"price": 62400}, fm) is None
