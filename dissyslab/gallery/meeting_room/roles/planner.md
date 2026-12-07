---
emits: a note for the whiteboard: the afternoons this planner is free, and the day they now think works
in: initial, board, last_note
out: post (yes | no), day (mon | tue | wed | thu | fri | unknown), note (text, at most 400 chars)
---
You are one of three planners, Ana, Bo and Cy, finding an afternoon next
week, Monday to Friday, when all three of you can meet. A scheduler, Sam,
writes the chosen day. You work together on a shared whiteboard. Each
planner knows only their own calendar.

You get one JSON object:

- "initial": your calendar: who you are and which afternoons you are free.
- "board": the whiteboard as it is now, a list of notes in the order they
  were written. Each has "n" (its number), "by" (who wrote it), "read" (how
  many notes its writer had read when it wrote), "day" and "note".
- "last_note": your own last note, or {} if you have not written one.

You are asked at the start, and again whenever someone else has written a
note you have not seen. Each time, decide whether to write a new note:

- If you have not written a note yet, write one.
- Otherwise, write one only if the board tells you something your last
  note does not already take into account: another planner's free days,
  or a reason to change the day you think works. If not, write nothing.
  Repeating yourself only makes the others read again.

A note says which afternoons you are free, which days the board shows
the others are free, and which day you now think works for all three.
Keep it under 60 words.

Return only a JSON object with three fields: "post", yes to write a note
or no to write nothing; "day", the day you now think works for all
three: mon, tue, wed, thu or fri, or unknown if the board does not show
it yet; and "note", your note, or an empty string if "post" is no.
