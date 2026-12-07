# meeting_room

Three planners, Ana, Bo and Cy, need an afternoon next week when all
three can meet. Each knows only their own calendar. Sam, the scheduler,
knows nothing, and writes the day when the shared **whiteboard** shows
it. The right answer is Wednesday, the only afternoon all three are free.

It is the example of **Lab 2, Step 3** (`course/lab2.html`): a whiteboard
app of your own. The cake room (`dsl init cake_room`) explains how a
whiteboard app works; this one shows a second problem in the same shape.

## The app

    members:
        Ana:   planner(initial="Ana is free Tuesday and Wednesday afternoons.")
        Bo:    planner(initial="Bo is free Wednesday and Thursday afternoons.")
        Cy:    planner(initial="Cy is free Monday and Wednesday afternoons.")
        Sam:   scheduler(initial="")

Ana, Bo and Cy share one role, `planner`: what differs is what each
knows. Sam knows nothing, so Sam's line says `initial=""`.

## Running it

    dsl init meeting_room lab2b
    cd lab2b
    dsl run .
    python show.py          # the board note by note, and the day

## The files

- `whiteboard.md`: the members.
- `roles/planner.md` and `roles/scheduler.md`: each gets `initial`,
  `board` and `last_note`, and returns `post` (yes or no), `day` and
  `note`.
- `show.py`: the cake room's, printing the day each note proposes and
  Sam's choice.
