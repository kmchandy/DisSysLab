"""
---
emits: the meeting day, once every planner's latest note names the same day
in: initial, board, last_note
out: post (yes | no), day (mon | tue | wed | thu | fri | unknown), note (text, at most 400 chars)
---
"""

PLANNERS = ("Ana", "Bo", "Cy")


class Scheduler:
    def __call__(self, item):
        latest = {}                          # each planner's latest day
        for note in item["board"]:
            if note["by"] in PLANNERS:
                latest[note["by"]] = note["day"]
        days = set(latest.values())
        if len(latest) == 3 and len(days) == 1 and "unknown" not in days:
            day = days.pop()
            if item["last_note"].get("day") != day:
                return {"post": "yes", "day": day,
                        "note": f"Ana, Bo and Cy all name {day}."}
        return {"post": "no", "day": "unknown", "note": ""}
