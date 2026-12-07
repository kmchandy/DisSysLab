# A cake vanished from the kitchen. It was Ann, Ben, Cal or Dee.
# Three detectives each hold one piece of evidence; Judy, the judge, holds
# none. They find out who on a shared whiteboard. `python show.py` shows
# the board after a run.

members:
    Pip: door_detective(initial=
        "Kitchen door key-card log, the whole day, midnight to midnight.\n"
        "Dee: no entries. Dee's card was not used all day, and the kitchen has no other door.")
    Quinn: shop_detective(initial=
        "Receipts from the shops in town.\n"
        "Shoe shop: Ben, paid 3:30. The shop's camera shows him there from 2 until 5.\n"
        "Bakery: no customers from the house.")
    Rae: garden_detective(initial=
        "Garden camera, back garden, 2:00 to 5:00, one frame a minute.\n"
        "Ann is in every frame, weeding the back bed.")
    Judy: judge(initial="")
