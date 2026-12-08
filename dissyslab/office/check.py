"""``dsl check`` for an office in the new syntax: every problem, nothing run.

``check_office(folder)`` reports, with line numbers, everything that
would stop ``dsl run`` from building the office, without building it:

1. the syntax of ``office.md`` (the first syntax error stops the check,
   because the lines after it cannot be trusted);
2. every kind that refers to nothing (:mod:`dissyslab.office.resolve`);
3. the front matter of every role and local component, and the packages
   its ``needs:`` lists that are not installed;
4. the arguments of English roles, routers, synchronizers and gates;
5. every nested office, checked the same way;
6. every arrow whose port does not exist.

It never constructs a role, source or sink: constructing one can load a
model or open a connection (paper port 8, finding 1). The checks in
steps 4 and 6 are the ones ``build`` itself makes, called here, so the
two cannot disagree.

An ``unassigned`` agent makes the office a draft (spec 3.5): it is
reported as a note, not a problem, because an unfinished office is not a
broken one.

Two notes are about what the office can *do* rather than whether it
runs. Guardrails are recommended, never required (spec, principle 6), so
both are notes:

- **Text from the open web can reach a sink that acts** (W11 in version
  1): a source that carries other people's words (:mod:`trust`) has a
  path to a sink that sends mail, posts, or calls out. Whoever writes
  those words is writing to a model, and through it to that sink.
- **A Python file reaches past the office's declared power**
  (:mod:`role_effects`, W12 in version 1): it imports a network or
  process module, or calls ``eval`` and the like. It reads imports; it
  cannot see what the code does.

Not here yet: the whole-network checks (an agent nothing reaches, work
that reaches no sink, a sink nothing feeds), spec section 9, W16-W32.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from dissyslab.agents.python_role import missing_packages
from dissyslab.office.build import (
    BuildError,
    _alarm,
    _gate,
    _Ports,
    _router,
    _runtime_connection,
    _synchronizer,
    english_args_problem,
    member_role_problems,
    role_names,
)
from dissyslab.office.frontmatter import FrontMatterError, read_front_matter
from dissyslab.office.model import Declaration, OfficeFile
from dissyslab.office.resolve import Found, resolve_office
from dissyslab.office.role_effects import scan_office
from dissyslab.office.load import load_office
from dissyslab.office.syntax import OfficeSyntaxError
from dissyslab.office.trust import is_acting_sink, is_untrusted_source, what_it_does


@dataclass
class Report:
    """What ``check_office`` found. ``ok`` when there are no problems."""

    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def _file_problems(decl: Declaration, found: Found, office_dir: Path) -> list[str]:
    """Front matter and ``needs:`` of a role or local component's file."""
    assert found.path is not None
    # as_posix: the office file names roles with `/`, and the message
    # should read the same on Windows as in the grammar reference.
    where = found.path.relative_to(office_dir).as_posix() \
        if found.path.is_relative_to(office_dir) else found.path.name
    try:
        fm = read_front_matter(found.path)
    except FrontMatterError as exc:
        return [f"line {decl.line}: {where}: {exc}"]
    problems: list[str] = []
    missing = missing_packages(fm)
    if missing:
        problems.append(
            f"line {decl.line}: {where} needs {', '.join(missing)}, not installed. "
            f"Run: pip install {' '.join(missing)}"
        )
    if found.language == "english":
        problem = english_args_problem(decl)
        if problem:
            problems.append(problem)
    return problems


def _reserved_problem(decl: Declaration, found: Found, office: OfficeFile) -> str | None:
    """Build a router, synchronizer, gate or alarm (cheap, nothing outside) to check its args."""
    build = {"router": lambda: _router(decl, office),
             "synchronizer": lambda: _synchronizer(decl, office),
             "gate": lambda: _gate(decl),
             "alarm": lambda: _alarm(decl, office)}.get(found.kind)
    if build is None:
        return None
    try:
        build()
    except BuildError as exc:
        return str(exc)
    return None


def _nested(
    decl: Declaration, office_dir: Path, stack: tuple[Path, ...], report: Report
) -> tuple[tuple[str, ...], tuple[str, ...]] | None:
    """Check a nested office; return its (inputs, outputs), or None if unusable."""
    args = dict(decl.args)
    rel = args.pop("path", None)
    if not isinstance(rel, str) or args:
        report.problems.append(
            f"line {decl.line}: a nested office is {decl.name}: office(path=\"<folder>\")."
        )
        return None
    sub_dir = (office_dir / rel).resolve()
    if not (sub_dir / "office.md").is_file():
        report.problems.append(f"line {decl.line}: there is no office.md in {sub_dir}.")
        return None
    if sub_dir in stack:
        report.problems.append(f"line {decl.line}: {sub_dir.name} contains itself.")
        return None
    sub_report, sub = _check(sub_dir, stack + (sub_dir,))
    prefix = f"in {rel.rstrip('/')}/office.md, "
    report.problems.extend(prefix + p for p in sub_report.problems)
    report.notes.extend(prefix + n for n in sub_report.notes)
    if sub is None:
        return None
    if not sub.inputs and not sub.outputs:
        report.problems.append(
            f"line {decl.line}: {sub_dir.name} has no inputs: or outputs:, so it "
            "cannot be part of another office."
        )
        return None
    return sub.inputs, sub.outputs


def _check(office_dir: Path, stack: tuple[Path, ...]) -> tuple[Report, OfficeFile | None]:
    report = Report()
    try:
        office = load_office(office_dir)
    except (OfficeSyntaxError, FileNotFoundError, ValueError) as exc:
        report.problems.append(str(exc))
        return report, None

    found, unresolved = resolve_office(office, office_dir)
    report.problems.extend(f"line {p.line}: {p.message}" for p in unresolved)

    ports = _Ports(found=found, inputs=office.inputs, outputs=office.outputs,
                   roles=role_names(office, found))
    for decl in office.declarations:
        f = found.get(decl.name)
        if f is None:
            continue
        if f.path is not None:
            report.problems.extend(_file_problems(decl, f, office_dir))
        elif f.kind == "unassigned":
            report.notes.append(
                f"line {decl.line}: {decl.name} is unassigned, so this office is a draft: "
                "it can be checked, not run."
            )
        elif f.kind == "office":
            sub_ports = _nested(decl, office_dir, stack, report)
            if sub_ports is not None:
                ports.nested[decl.name] = sub_ports
        else:
            problem = _reserved_problem(decl, f, office)
            if problem:
                report.problems.append(problem)

    for c in office.connections:
        ends = (c.sender.name, c.receiver.name)
        if any(n not in found and n not in office.inputs + office.outputs for n in ends):
            continue  # already reported as a kind that refers to nothing
        if any(found.get(n) is not None and found[n].kind == "office"
               and n not in ports.nested for n in ends):
            continue  # the nested office itself is already reported
        try:
            _runtime_connection(c, ports)
        except BuildError as exc:
            report.problems.append(str(exc))

    report.problems.extend(_chat_reply_without_page(office, found))
    report.problems.extend(member_role_problems(office, found))
    report.notes.extend(_router_values(office, found))
    report.notes.extend(_duplicate_arrows(office))
    report.notes.extend(_untrusted_reaches_acting(office, found))
    report.notes.extend(_python_reach(office, found, office_dir))
    return report, office


def _chat_reply_without_page(office: OfficeFile, found: dict[str, Found]) -> list[str]:
    """chat_reply answers turns a chat_page received; with no chat_page on its
    port, every reply is lost. Lab 1, 17 Nov 2026: Step 5's swap was made for
    the source and not the sink, `dsl check` said nothing, and the run paid
    for sixteen replies that went nowhere."""
    if office.inputs:
        return []  # a nested office: its customers may come from the parent
    from dissyslab.components.chat_page import DEFAULT_PORT

    def port(d: Declaration) -> object:
        return d.args.get("port", DEFAULT_PORT)

    def builtin(d: Declaration, kind: str) -> bool:
        f = found.get(d.name)
        return f is not None and f.origin == "builtin" and d.kind == kind

    pages = {port(d) for d in office.sources if builtin(d, "chat_page")}
    replies = {port(d) for d in office.sinks if builtin(d, "chat_reply")}
    # The other half (Lab 1 review, 8 Dec 2026): the sink swapped and the
    # source not, so the page takes customers' words and never shows a reply.
    unanswered = [
        f"line {d.line}: {d.name} is a chat page on port {port(d)}, but no chat_reply "
        f"sink in this office is on that port, so the page would never show a reply. "
        "If the office reads a file, use file_source instead "
        "(Lab 1, Step 5: swap both pairs of lines, the source and the sink)."
        for d in office.sources if builtin(d, "chat_page") and port(d) not in replies
    ]
    return unanswered + [
        f"line {d.line}: {d.name} shows replies in the chat page, but no chat_page "
        f"source in this office is on port {port(d)}, so every reply would be lost. "
        "If the office reads a file, record its replies with jsonl_recorder instead "
        "(Lab 1, Step 5: swap both pairs of lines, the source and the sink)."
        for d in office.sinks if builtin(d, "chat_reply") and port(d) not in pages
    ]


def _untrusted_reaches_acting(office: OfficeFile, found: dict[str, Found]) -> list[str]:
    """A note for each acting sink that text from an untrusted source can reach.

    Reachability over the arrows of this office; a nested office passes
    everything through (its own sinks are checked when it is). An
    **author that declares** ``out:`` is a barrier: it sends new messages
    holding only the fields it lists, and anything else is dropped (spec
    4.5), so the source's text does not get past it. An annotator is not:
    the message it passes on still carries everything that came in. Nor is
    any agent's ``refused`` outbox: a refusal goes out as the message the
    agent received, so the source's text goes with it.
    """
    def builtin(decls: tuple[Declaration, ...], test: Callable[[str], bool]) -> list[Declaration]:
        return [d for d in decls if d.name in found and found[d.name].origin == "builtin"
                and test(d.kind)]

    untrusted = {d.name: d for d in builtin(office.sources, is_untrusted_source)}
    acting = builtin(office.sinks, is_acting_sink)
    if not untrusted or not acting:
        return []
    feeds: dict[str, set[tuple[str, str | None]]] = {}
    for c in office.connections:
        feeds.setdefault(c.receiver.name, set()).add((c.sender.name, c.sender.port))
    notes: list[str] = []
    for sink in acting:
        seen: set[str] = set()
        walked: set[str] = set()
        stack = [sink.name]
        while stack:
            name = stack.pop()
            for sender, port in feeds.get(name, ()):
                seen.add(sender)
                passes = port == "refused" or not _is_barrier(found.get(sender))
                if passes and sender not in walked:
                    walked.add(sender)
                    stack.append(sender)
        upstream = sorted(n for n in untrusted if n in seen)
        if upstream:
            notes.append(
                f"line {sink.line}: text from {', '.join(upstream)} can reach {sink.name}, "
                f"which {what_it_does(sink.kind)}. Whoever writes what those sources carry "
                "is writing to a model, and through it to this sink. If that is not what "
                "you meant, put an author role before the sink that sends on only fields "
                "you chose -- a label, a score, a URL -- listed in its out:. An annotator "
                "cannot do this: the message it passes on keeps the original text."
            )
    return notes


def _declared_values(found: Found | None, field_name: str) -> tuple[str, ...]:
    """The values a role's front matter lists for ``field_name``, or ()."""
    if found is None or found.path is None:
        return ()
    try:
        fm = read_front_matter(found.path)
    except FrontMatterError:
        return ()  # reported as a problem already
    fields = list(fm.outputs or ())
    for c in fm.conditionals:
        fields.extend(c.fields)
    for f in fields:
        if f.name == field_name and f.values:
            return tuple(f.values)
    return ()


def _duplicate_arrows(office: OfficeFile) -> list[str]:
    """An arrow written twice is two connections: every message goes along
    it twice. Legal, and almost never meant, so a note, not a problem.

    Micro-course review, 8 Dec 2026: ``Rex.approve -> console_printer``
    written twice printed each approved ticket twice, and ``dsl check``
    said nothing. ``Felix -> Rex`` and ``Felix.out -> Rex.in`` are the
    same arrow.
    """
    notes: list[str] = []
    first: dict[tuple[str, str, str, str], int] = {}
    for c in office.connections:
        key = (c.sender.name, c.out_port, c.receiver.name, c.in_port)
        if key not in first:
            first[key] = c.line
            continue
        where = "twice on this line" if first[key] == c.line else f"on line {first[key]} too"
        notes.append(
            f"line {c.line}: {c.sender} -> {c.receiver} is written {where}, so every "
            "message goes along it twice. Delete one, unless that is what you mean."
        )
    return notes


def _router_values(office: OfficeFile, found: dict[str, Found]) -> list[str]:
    """Compare each router's outboxes with the values the roles feeding it declare.

    A role that lists its values (``out: verdict (publish | revise)``)
    says which outboxes a router on that field can ever use. An outbox
    naming another value can receive nothing -- usually a misspelling --
    and a value with no outbox and no ``otherwise`` will fail at run time.
    Notes, not problems (spec 9, W26 and W27): a role with no listed
    values, or a router fed by something else, is not checked.
    """
    notes: list[str] = []
    for d in office.agents:
        f = found.get(d.name)
        on = d.args.get("on")
        if f is None or f.kind != "router" or not isinstance(on, str):
            continue
        feeders = [c.sender.name for c in office.connections if c.receiver.name == d.name]
        declared: dict[str, tuple[str, ...]] = {}
        for name in feeders:
            values = _declared_values(found.get(name), on)
            if values:
                declared[name] = values
        if not declared or len(declared) != len(feeders):
            continue  # some feeder does not say: nothing can be concluded
        allowed = list(dict.fromkeys(v for vs in declared.values() for v in vs))
        who = ", ".join(declared)
        outboxes = {c.sender.port: c.line for c in office.connections
                    if c.sender.name == d.name and c.sender.port}
        for port, line in sorted(outboxes.items(), key=lambda p: p[1]):
            if port != "otherwise" and port not in allowed:
                near = difflib.get_close_matches(port, allowed, n=1)
                hint = f" Did you mean '{near[0]}'?" if near else ""
                notes.append(
                    f"line {line}: {d.name}.{port} can never be used: {who} declares "
                    f"{on} as {' | '.join(allowed)}.{hint}"
                )
        if "otherwise" not in outboxes:
            for v in allowed:
                if v not in outboxes:
                    notes.append(
                        f"line {d.line}: {d.name} has no outbox for {on} '{v}' "
                        f"(declared by {who}) and no otherwise; such a message "
                        "would fail at run time."
                    )
    return notes


def _is_barrier(f: Found | None) -> bool:
    """An author with a declared ``out:``: only its listed fields pass it."""
    if f is None or f.path is None or f.origin == "reserved":
        return False
    try:
        fm = read_front_matter(f.path)
    except FrontMatterError:
        return False
    return fm.kind == "author" and fm.outputs is not None


def _python_reach(office: OfficeFile, found: dict[str, Found], office_dir: Path) -> list[str]:
    """A note for each Python file in the office that reaches past its sinks."""
    lines = {f.path: office.names[name] for name, f in found.items() if f.path is not None}
    by_file: dict[Path, list[str]] = {}
    for effect in scan_office(office_dir):
        by_file.setdefault(effect.path, []).append(effect.detail)
    notes: list[str] = []
    for path, details in sorted(by_file.items()):
        where = f"line {lines[path]}: " if path in lines else ""
        notes.append(
            f"{where}{path.parent.name}/{path.name} {'; '.join(details)}. An office's "
            "declared power is its sources and sinks; Python inside a role can act "
            "outside them, and this check only reads imports. If you did not write "
            "this file, read it."
        )
    return notes


def check_office(office_dir: Path) -> Report:
    """Every problem in the office at ``office_dir``, without building it."""
    office_dir = office_dir.resolve()
    report, _ = _check(office_dir, (office_dir,))
    report.problems.sort(key=_line_number)
    report.notes.sort(key=_line_number)
    return report


def _line_number(text: str) -> int:
    """The N of a leading ``line N:``; problems inside a nested office sort last."""
    head = text.split(":", 1)[0]
    return int(head[5:]) if head.startswith("line ") and head[5:].isdigit() else 10**9


def format_report(name: str, report: Report, file: str = "office.md") -> str:
    """The report as ``dsl check`` prints it; ``file`` is office.md or whiteboard.md."""
    lines = [f"{name}/{file}:"]
    lines += [f"  problem: {p}" for p in report.problems]
    lines += [f"  note: {n}" for n in report.notes]
    if report.ok:
        lines.append("  no problems found." if not report.notes else "  no other problems.")
    return "\n".join(lines) + "\n"
