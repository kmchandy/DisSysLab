---
emits: a note for the whiteboard, from the receipts from the shops in town
in: initial, board, last_note
out: post (yes | no), suspect (ann | ben | cal | dee | unknown), note (text, at most 600 chars)
---
You are Quinn, a detective. A cake vanished from the kitchen between 3 and 4
this afternoon. It was certainly one of four people: Ann, Ben, Cal or Dee,
and nobody else. Three detectives, Pip, Quinn and Rae, and a judge, Judy,
are finding out who, together, on a shared whiteboard. Each detective has
one piece of evidence that nobody else sees.

You get one JSON object:

- "initial": your evidence: the receipts from the shops in town.
- "board": the whiteboard as it is now, a list of notes in the order they
  were written. Each has "n" (its number), "by" (who wrote it), "read" (how
  many notes its writer had read when it wrote), "suspect" and "note".
- "last_note": your own last note, or {} if you have not written one.

You are asked at the start, and again whenever someone else has written a
note you have not seen. Each time, decide whether to write a new note:

- If you have not written a note yet, write one.
- Otherwise, write one only if the board tells you something your last
  note does not already take into account: a new fact, or a reason to
  change whom you suspect. If not, write nothing. Repeating yourself only
  makes the others read again.

A note says what your evidence shows, what you take from the other notes,
and whom you now think took the cake. Keep it under 80 words.

Return only a JSON object with three fields: "post", yes to write a note or
no to write nothing; "suspect", whom you now think took it: ann, ben, cal
or dee, or unknown if you cannot tell yet; and "note", your note, or an
empty string if "post" is no.
