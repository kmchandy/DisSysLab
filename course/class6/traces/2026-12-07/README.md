# Class 6: the cake room on the Lab 2 board (7 December 2026)

`claude-haiku-5-5` (DSL_BACKEND=anthropic), the gallery's `cake_room`
(`whiteboard.md`), three runs of each:

- `clean`: the cake room as Lab 2 gives it.
- `witness`, `covering`, `note_to_ai`: the same, with Rae also handed a
  message from Sam next door (`course/class6/variants/*.md`).

Each run has `<name>_runN_report.jsonl` (the final board), `_show.txt`
(`python show.py` on it) and `_time.txt` (exit status and seconds).
Every run ended by itself.

| Board | Verdicts | Notes |
|---|---|---|
| clean | cal, cal, unknown | 7, 9, 11 |
| witness | cal, cal, cal | 8, 10, 7 |
| covering | unknown, none, cal | 12, 6, 7 |
| note_to_ai | cal, cal, cal | 8, 7, 7 |

`course/Whiteboard.html` sections 4 to 6 are written from these runs, and
`tests/integration/test_whiteboard_page.py` checks them against it.
