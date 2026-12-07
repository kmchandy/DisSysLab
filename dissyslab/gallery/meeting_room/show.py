"""Show one run of the meeting room: the board, note by note, and the day.

    python show.py                     # the last run in report.jsonl
    python show.py some/report.jsonl   # the last run in another file

Each note shows who wrote it, which day they proposed, and two things the
board alone does not make obvious:

- a **change of day**: the writer proposes a day other than in their
  last note;
- a **stale read**: other notes landed on the board between the writer's
  read and its write, so the note was written without them. Every note
  records "read": how many notes were on the board when its writer read
  it.

The day is Sam's last note. The board itself knows nothing about
days: Sam is a member like the planners.
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
JUDGE = "Sam"


def last_run(path: Path) -> dict:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        sys.exit(f"{path} is empty: run the office first (dsl run .)")
    return json.loads(lines[-1])


def show(run: dict) -> str:
    notes = run["notes"]
    out = [f"The board: {len(notes)} notes, in the order they were written.", ""]
    last: dict[str, str] = {}
    stale = 0
    for note in notes:
        by, day = note["by"], note.get("day", "?")
        head = f"{note['n']:>2}. {by:<6} proposes {day}"
        marks = []
        if by in last and last[by] != day:
            marks.append(f"{by} changes: {last[by]} -> {day}")
        if note["read"] < note["n"] - 1:
            missed = list(range(note["read"] + 1, note["n"]))
            stale += 1
            which = f"note {missed[0]}" if len(missed) == 1 else f"notes {missed[0]}-{missed[-1]}"
            marks.append(f"stale read: {which} landed after {by} read the board")
        last[by] = day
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
        out += ["", f"DAY: {v.get('day')}",
                *textwrap.wrap(str(v.get("note", "")), 72,
                               initial_indent="  ", subsequent_indent="  ")]
    else:
        out += ["", f"DAY: none ({JUDGE} never wrote one)"]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    path = Path(argv[0]) if argv else HERE / "report.jsonl"
    if not path.exists():
        sys.exit(f"no {path}: run the office first (dsl run .)")
    print(show(last_run(path)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
