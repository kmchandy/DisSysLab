"""Show one run of the cake room: the board, note by note, and the verdict.

    python show.py                     # the run in report.jsonl
    python show.py some/report.jsonl   # the last run in another file

Each `dsl run .` replaces report.jsonl, so to keep a run, save what this
prints: python show.py > run1.txt

Each note shows who wrote it, whom they suspected, and two things the
board alone does not make obvious:

- a **change of mind**: the writer suspects someone other than in their
  last note;
- a **stale read**: other notes landed on the board between the writer's
  read and its write, so the note was written without them. Every note
  records "read": how many notes were on the board when its writer read
  it.

The verdict is Judy's last note. The board itself knows nothing about
verdicts: Judy is a member like the detectives.
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
# For your own app, change these four lines: the member whose last note
# is the answer, the field of a note that holds it, the word printed
# before it, and the heading of the answer.
JUDGE = "Judy"
FIELD = "suspect"
VERB = "suspects"
ANSWER = "VERDICT"


def last_run(path: Path) -> dict:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        sys.exit(f"{path} is empty. Either the office has not run yet (dsl run .), "
                 "or the last run did not finish: a refused reply stops it "
                 "(see refused.jsonl), and so does Ctrl-C.")
    run = json.loads(lines[-1])
    if "notes" not in run:
        sys.exit(f"{path} is not a board written by this version of the whiteboard "
                 "(no \"notes\"): was it made by version 1?")
    return run


def show(run: dict) -> str:
    notes = run["notes"]
    out = [f"The board: {len(notes)} note{'' if len(notes) == 1 else 's'}, "
           "in the order they were written.", ""]
    last: dict[str, str] = {}
    stale = 0
    for note in notes:
        by, suspect = note["by"], note.get(FIELD, "?")
        head = f"{note['n']:>2}. {by:<6} {VERB} {suspect}"
        marks = []
        if by in last and last[by] != suspect:
            marks.append(f"{by} changes: {last[by]} -> {suspect}")
        if note["read"] < note["n"] - 1:
            missed = list(range(note["read"] + 1, note["n"]))
            stale += 1
            which = f"note {missed[0]}" if len(missed) == 1 else f"notes {missed[0]}-{missed[-1]}"
            marks.append(f"stale read: {which} landed after {by} read the board")
        last[by] = suspect
        out.append(head)
        out += textwrap.wrap(str(note.get("note", "")), 72,
                             initial_indent="      ", subsequent_indent="      ")
        out += [f"      [{m}]" for m in marks]
        out.append("")
    out.append("Where each member ended: " +
               (", ".join(f"{by} {s}" for by, s in last.items()) or "nobody wrote"))
    out.append(f"Stale reads: {stale}")
    verdicts = [n for n in notes if n["by"] == JUDGE]
    if verdicts:
        v = verdicts[-1]
        out += ["", f"{ANSWER}: {v.get(FIELD)}",
                *textwrap.wrap(str(v.get("note", "")), 72,
                               initial_indent="  ", subsequent_indent="  ")]
    else:
        out += ["", f"{ANSWER}: none ({JUDGE} never wrote one)"]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    path = Path(argv[0]) if argv else HERE / "report.jsonl"
    if not path.exists():
        sys.exit(f"no {path}: run the office first (dsl run .)")
    print(show(last_run(path)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
