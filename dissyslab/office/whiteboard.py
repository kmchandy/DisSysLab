"""A whiteboard app: ``whiteboard.md``, and the office it becomes.

A folder holds an office (``office.md``, a network the author wires) or a
whiteboard app (``whiteboard.md``, members who share one board), never
both. A whiteboard app names its members, one line each::

    members:
        Pip:   door_detective(initial="The door log: ...", polling_interval=2, max_notes=5)
        Quinn: shop_detective(initial="The receipts: ...")
        Judy:  judge(initial="")

The name before the colon is the member; the kind after it is the
member's role, an English role in ``roles/``; ``initial`` is what only
that member knows at the start (``initial=""`` when it knows nothing); ``polling_interval``
(seconds, default 2) and ``max_notes`` (default 5) are the member's
settings.

Nothing here runs anything. :func:`expand` turns the members into the
office that would be written by hand -- a starter, the board, a router
for the board's replies, a recorder for its report, and for each member
the member agent, its router, its role and its alarm -- and that office
is checked, drawn and run like any other. ``dsl expand .`` prints it.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dissyslab.office.model import Connection, Declaration, OfficeFile, PortRef
from dissyslab.office.syntax import (
    _HEADING,
    _IDENT,
    OfficeSyntaxError,
    _logical_lines,
    _parse_call,
    _strip_end,
)

#: The settings a member line may give, and their defaults.
SETTINGS: dict[str, Any] = {"initial": "", "polling_interval": 2, "max_notes": 5}

#: Where the board's final report is written, in the app's folder.
REPORT = "report.jsonl"

#: Names the expansion uses for itself; a member may not take them.
FIXED_NAMES = ("start", "Board", "Rex", "report")


@dataclass(frozen=True)
class Member:
    """One line under ``members:``."""

    name: str
    role: str
    initial: str
    polling_interval: float
    max_notes: int
    line: int


def parse_whiteboard_text(text: str) -> list[Member]:
    """The members of a whiteboard app. Raises ``OfficeSyntaxError``."""
    raw_lines = text.splitlines()
    in_members = False
    members: list[Member] = []
    names: dict[str, int] = {}

    for line, joined in _logical_lines(text):
        raw = raw_lines[line - 1].strip()
        code = _strip_end(joined)
        heading = _HEADING.match(code)
        if heading:
            if heading.group(1).lower() != "members":
                raise OfficeSyntaxError(
                    line, raw, "a whiteboard app has one section, members:, "
                    "with one line per member: Name: role(initial=\"...\")."
                )
            in_members = True
            continue
        if not in_members:
            raise OfficeSyntaxError(line, raw, "this line is not under members:.")
        if "->" in code or "→" in code:
            raise OfficeSyntaxError(
                line, raw, "a whiteboard app has no connections: the board connects "
                "every member. For a network you wire yourself, write an office.md."
            )

        name, colon, rest = code.partition(":")
        name = name.strip()
        if not colon or not rest.strip():
            raise OfficeSyntaxError(line, raw, "each member is a line Name: role(initial=\"...\").")
        if not _IDENT.match(name):
            raise OfficeSyntaxError(line, raw, f"{name!r} is not a name.")
        if name in names:
            raise OfficeSyntaxError(
                line, raw, f"{name!r} is already a member, on line {names[name]}."
            )
        if name in FIXED_NAMES:
            raise OfficeSyntaxError(
                line, raw, f"{name!r} is a name the whiteboard uses for itself "
                f"({', '.join(FIXED_NAMES)}): choose another."
            )
        role, args = _parse_call(rest.strip(), line, raw)
        unknown = sorted(set(args) - set(SETTINGS))
        if unknown:
            raise OfficeSyntaxError(
                line, raw, f"a member has no setting {unknown[0]!r}; "
                f"its settings are {', '.join(SETTINGS)}."
            )
        settings = {**SETTINGS, **args}
        if not isinstance(settings["initial"], str):
            raise OfficeSyntaxError(line, raw, "initial is text, in quotes.")
        interval = settings["polling_interval"]
        if isinstance(interval, bool) or not isinstance(interval, (int, float)) or interval <= 0:
            raise OfficeSyntaxError(line, raw, "polling_interval is a number of seconds, more than 0.")
        limit = settings["max_notes"]
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise OfficeSyntaxError(line, raw, "max_notes is a whole number, at least 1.")
        names[name] = line
        members.append(Member(name, role, settings["initial"], interval, limit, line))

    if not members:
        raise OfficeSyntaxError(
            1, raw_lines[0].strip() if raw_lines else "",
            "a whiteboard app needs members:, with one line per member.",
        )
    owner: dict[str, str] = {}
    for m in members:
        for agent in _names_of(m.name):
            if agent in owner:
                raise OfficeSyntaxError(
                    m.line, raw_lines[m.line - 1].strip(),
                    f"{m.name!r} would need an agent called {agent!r}, and {owner[agent]} "
                    "has one already: choose another name.",
                )
            owner[agent] = m.name
    return members


def _names_of(member: str) -> tuple[str, str, str, str]:
    """The four agents one member becomes."""
    return member, f"{member}Out", f"{member}Role", f"{member}_alarm"


def expand(members: list[Member]) -> OfficeFile:
    """The office a whiteboard app is, as if written by hand."""
    first = members[0].line
    decl = Declaration
    sources = (decl("start", "starter", {}, "sources", first),)
    sinks = (decl("report", "jsonl_recorder", {"path": REPORT}, "sinks", first),)
    agents: list[Declaration] = [
        decl("Board", "whiteboard", {"members": [m.name for m in members]}, "agents", first),
        decl("Rex", "router", {"on": "to"}, "agents", first),
    ]
    conns: list[Connection] = []

    def link(a: str, b: str, line: int) -> None:
        sa, _, pa = a.partition(".")
        sb, _, pb = b.partition(".")
        conns.append(Connection(PortRef(sa, pa or None), PortRef(sb, pb or None), line))

    link("Board", "Rex", first)
    link("Rex.report", "report", first)
    for m in members:
        x, out, role, alarm = _names_of(m.name)
        agents += [
            decl(x, "whiteboard_member",
                 {"name": x, "initial": m.initial,
                  "polling_interval": m.polling_interval, "max_notes": m.max_notes},
                 "agents", m.line),
            decl(out, "router", {"on": "send"}, "agents", m.line),
            decl(role, m.role, {}, "agents", m.line),
            decl(alarm, "alarm", {}, "agents", m.line),
        ]
        link("start", x, m.line)
        link(x, out, m.line)
        link(f"{out}.board", "Board", m.line)
        link(f"{out}.role", role, m.line)
        link(role, x, m.line)
        link(f"{out}.alarm", alarm, m.line)
        link(alarm, x, m.line)
        link(f"Rex.{x}", x, m.line)

    every = sources + sinks + tuple(agents)
    return OfficeFile(sources=sources, sinks=sinks, agents=tuple(agents),
                      connections=tuple(conns),
                      names={d.name: d.line for d in every})


def office_text(members: list[Member]) -> str:
    """The expanded office written out as an ``office.md`` would be."""
    office = expand(members)

    def call(d: Declaration) -> str:
        if not d.args:
            return d.kind
        return f"{d.kind}({', '.join(f'{k}={v!r}' for k, v in d.args.items())})"

    width = max(len(d.name) for d in office.declarations) + 1
    out = ["# The office this whiteboard app becomes (dsl expand).", ""]
    for section, decls in (("sources", office.sources), ("sinks", office.sinks),
                           ("agents", office.agents)):
        out.append(f"{section}:")
        for d in decls:
            out.append(f"    {(d.name + ':').ljust(width)} {call(d)}")
        out.append("")
    out.append("connections:")
    out += [f"    {c}" for c in office.connections]
    return "\n".join(out) + "\n"


def parse_whiteboard_file(path: Path) -> list[Member]:
    return parse_whiteboard_text(path.read_text(encoding="utf-8"))
