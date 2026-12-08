# Offices behind the micro-course's illustrations

`course/microcourse.html` shows six offices that are not in the gallery
(tagged "illustration" on the slides): `requests` (an LLM author),
`refunds` (the gallery's clerk, no gate), `felix` (the gallery's
`topic_filter`, with a model that answers "maybe"), `booking` (a sink
with `in:`), `refund_guard` (a Python author that compares two
amounts, which a contract cannot) and `two_filters` (two agents, Felix and Fiona, playing one
role). `tests/integration/test_course_pages.py` runs each one, with
the scripted model where a model is needed, and checks that every line of
output the slides quote is what `dsl run` prints. `refunds`, `felix` and
`two_filters` take their roles from the gallery at test time, so they cannot drift.

`course/microcourse_whiteboard.html`, the whiteboard micro-course, has
one: `python_scheduler`, the gallery's `meeting_room` with Sam's English
role replaced by `roles/scheduler.py`, a Python role. At test time
`tests/integration/test_whiteboard_microcourse.py` copies `meeting_room`
from the gallery and drops this file in, so only Sam's role is new.

`sports_filter` is the new role written on the network micro-course's
"Writing a new role" screen. `tests/integration/test_microcourse_basics.py`
copies `org_news_filter`, adds this role and `Sol: sports_filter`, and
checks what `dsl check` prints.
