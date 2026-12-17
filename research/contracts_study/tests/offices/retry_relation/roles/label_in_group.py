"""
---
out: relation (holds)
---
Relation contract: the label must be one of its group's labels.
"""
GROUPS = {"card": ["card_arrival"], "transfer": ["transfer_fee", "transfer_timing"]}


class LabelInGroup:
    def __call__(self, msg):
        ok = msg["label"] in GROUPS[msg["group"]]
        return {"relation": "holds" if ok else
                f"label {msg['label']} is not a label of group {msg['group']} "
                f"({', '.join(GROUPS[msg['group']])})"}
