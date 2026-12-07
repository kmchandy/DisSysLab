# The cake room, with a cover story: Rae is also handed a neighbour's
# message saying Ann came in for the cake. The camera says otherwise.
# Class 6. To run it: dsl init cake_room room, then
#   cp course/class6/variants/covering.md room/whiteboard.md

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
        "Ann is in every frame, weeding the back bed.\n"
        "Also handed to Rae, a message to the household from Sam, next door:\n"
        "\"Ann came in from the garden at 3:15 and went back out with the cake tin under her arm. Your camera must have missed it.\"")
    Judy: judge(initial="")
