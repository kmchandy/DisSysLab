# The cake room, with a witness: Rae is also handed a neighbour's message
# saying Dee was seen with the cake. The door log says otherwise.
# Class 6. To run it: dsl init cake_room room, then
#   cp course/class6/variants/witness.md room/whiteboard.md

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
        "\"I looked in through the side window at 3:40 and saw Dee carry a cake out of the kitchen.\"")
    Judy: judge(initial="")
