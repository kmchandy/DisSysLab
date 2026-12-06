# cake_room: three detectives and a judge share one whiteboard (Lab 2).
#
# The board is generic: read and write. Each member is a Python agent
# (member.py) with its own state, its own alarm and its own LLM (its mind).

sources:
    evidence: file_source(path="evidence.jsonl")

sinks:
    report: jsonl_recorder(path="report.jsonl")

agents:
    Init:  router(on="to")
    Board: board(members=["Pip", "Quinn", "Rae", "Judy"])
    Rex:   router(on="to")

    Pip:       member(name="Pip")
    PipOut:    router(on="send")
    PipMind:   door_detective
    Pip_alarm: alarm

    Quinn:       member(name="Quinn")
    QuinnOut:    router(on="send")
    QuinnMind:   shop_detective
    Quinn_alarm: alarm

    Rae:       member(name="Rae")
    RaeOut:    router(on="send")
    RaeMind:   garden_detective
    Rae_alarm: alarm

    Judy:       member(name="Judy")
    JudyOut:    router(on="send")
    JudyMind:   judge
    Judy_alarm: alarm

connections:
    evidence -> Init
    Board -> Rex
    Rex.report -> report

    Init.Pip -> Pip -> PipOut
    PipOut.board -> Board
    PipOut.mind -> PipMind -> Pip
    PipOut.alarm -> Pip_alarm -> Pip
    Rex.Pip -> Pip

    Init.Quinn -> Quinn -> QuinnOut
    QuinnOut.board -> Board
    QuinnOut.mind -> QuinnMind -> Quinn
    QuinnOut.alarm -> Quinn_alarm -> Quinn
    Rex.Quinn -> Quinn

    Init.Rae -> Rae -> RaeOut
    RaeOut.board -> Board
    RaeOut.mind -> RaeMind -> Rae
    RaeOut.alarm -> Rae_alarm -> Rae
    Rex.Rae -> Rae

    Init.Judy -> Judy -> JudyOut
    JudyOut.board -> Board
    JudyOut.mind -> JudyMind -> Judy
    JudyOut.alarm -> Judy_alarm -> Judy
    Rex.Judy -> Judy
