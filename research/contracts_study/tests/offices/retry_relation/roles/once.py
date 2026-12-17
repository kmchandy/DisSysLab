"""
---
kind: author
---
Send a refused message back once, without the refused answer; drop it the second time.
"""


class Once:
    def __init__(self):
        self.seen = set()

    def __call__(self, msg):
        if msg["id"] in self.seen:
            return []
        self.seen.add(msg["id"])
        return [{k: v for k, v in msg.items() if k != "label"}]
