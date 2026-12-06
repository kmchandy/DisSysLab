# Lab 2 runs, 6 December 2026: the generic whiteboard

Three runs of `dissyslab/gallery/cake_room` as rebuilt on 6 December
(read/write board, each member Python with its own alarm and LLM, Judy a
member, termination by "nothing" at the current count). Model:
`claude-haiku-5-5`, the Anthropic default (`DSL_BACKEND=anthropic`, no
`ANTHROPIC_MODEL` set). Evidence: `evidence.jsonl` here, which is
`evidence/clean.jsonl`. Run by Claude on Mani's machine, in a copy made
with `dsl init cake_room lab2`.

For each run: `runN_report.jsonl` (what the board wrote to `report.jsonl`)
and `runN_show.txt` (`python show.py` on it).

| Run | Notes | First writers | Stale reads | Judy's verdict | Model calls |
|---|---|---|---|---|---|
| 1 | 6 | Quinn, Rae, Pip | 4 | none | 12 |
| 2 | 7 | Quinn, Rae, Pip | 5 | cal | 12 |
| 3 | 7 | Quinn, Rae, Pip | 5 | cal | 12 |

Every run ended by itself, in about 17 to 18 seconds: the board detected
termination and every member stopped.

**Run 1 used the first `judge.md`**, which told Judy to write only when
"the board shows every suspect but one cleared". The detectives all named
Cal but hedged ("unless the kitchen is visible from the garden",
"provisional"), Judy said nothing each of the three times she was asked,
and the run ended with no verdict. After run 1, `judge.md` was changed:
Judy writes when the detectives' evidence together rules out all but one,
and a detective's caution is not evidence against its own finding. Runs 2
and 3 used the changed prompt.
