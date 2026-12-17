# relation check test

sources:
    items: file_source(path="items.jsonl")

sinks:
    jsonl_recorder(path="answers.jsonl")

agents:
    Label: labeller(ai="small")
    Check: label_in_group
    Once: once

connections:
    items -> Label -> Check -> jsonl_recorder
    Check.refused -> Once -> Label
