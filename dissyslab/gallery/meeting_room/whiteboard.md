# meeting_room, Lab 2 Step 3's example: a meeting day from three people's calendars.
# Each planner knows only their own free afternoons; Sam, the scheduler,
# knows nothing and writes the day when the board shows it.
# The right answer is Wednesday: the only afternoon all three are free.

members:
    Ana:   planner(initial="Ana is free Tuesday and Wednesday afternoons.")
    Bo:    planner(initial="Bo is free Wednesday and Thursday afternoons.")
    Cy:    planner(initial="Cy is free Monday and Wednesday afternoons.")
    Sam:   scheduler(initial="")
