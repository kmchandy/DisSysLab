"""From an office folder to a running network (spec section 8).

``build_office(folder)`` does, in order, the steps spec section 8 lists,
and nothing else:

1. parse ``office.md`` (:mod:`dissyslab.office.syntax`);
2. find what every kind refers to (:mod:`dissyslab.office.resolve`);
   every problem is reported together, with its line, before anything is
   built;
3. build each source and sink -- a built-in one through the component
   registry, a local one from the office's ``sources/`` or ``sinks/``
   folder (one class, constructed with its arguments);
4. build each role as an annotator or author agent
   (:mod:`dissyslab.agents`): an English role from its text and ``ai=``,
   a Python role from its one class and its arguments;
5. connect them, one runtime connection per arrow.

``run_office(folder)`` builds and runs, from inside the office folder so
that relative paths in the office file mean what they say, and returns
the exit code: 0 when every message was handled, 1 otherwise.

A draft (an ``unassigned`` agent) is not run: it gets a clear error
naming the line (spec 3.5).
"""

from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from dissyslab.agents.english import english_call
from dissyslab.agents.python_role import python_instance
from dissyslab.agents.role_agent import REFUSED, role_agent
from dissyslab.agents.router import RouterAgent
from dissyslab.agents.synchronizer import SynchronizerAgent
from dissyslab.office.frontmatter import read_front_matter
from dissyslab.office.model import Connection, Declaration, OfficeFile
from dissyslab.office.resolve import Found, resolve_office
from dissyslab.office.load import load_office
from dissyslab.office.syntax import parse_office_file
from dissyslab.runtime.agent import Agent
from dissyslab.runtime.network import Network

#: The runtime's names for a role's, source's and sink's single ports.
RUNTIME_OUT = "out_"
RUNTIME_IN = "in_"


class BuildError(Exception):
    """An office that cannot be built, with every reason found."""


# ── Sources and sinks ──────────────────────────────────────────────────────


def _builtin_component(decl: Declaration) -> Agent:
    """A source or sink from the component registry (:mod:`dissyslab.office.components`)."""
    from dissyslab.office.components import ComponentError, build_component

    try:
        return build_component(decl)
    except ComponentError as exc:
        raise BuildError(f"line {decl.line}: {exc}") from None


def _local_component(decl: Declaration, found: Found) -> Agent:
    """A source or sink from the office's own folder: one class.

    A local source's instance is called with no arguments and returns the
    next message, or None when it has no more. A local sink's instance is
    called with each message, after the message is checked against the
    sink's ``in:`` if it declares one (:mod:`dissyslab.agents.checked_sink`).
    """
    from dissyslab.agents.checked_sink import sink_agent
    from dissyslab.blocks import Source

    assert found.path is not None
    fm = read_front_matter(found.path)
    instance = python_instance(found.path, fm, dict(decl.args))
    if not callable(instance):
        raise BuildError(f"line {decl.line}: {found.path.name}'s class has no __call__.")
    block: Agent
    if decl.section == "sources":
        block = Source(fn=instance, name=decl.name)
    else:
        block = sink_agent(fn=instance, name=decl.name, front_matter=fm)
    return block


# ── Agents ─────────────────────────────────────────────────────────────────


def english_args_problem(decl: Declaration) -> str | None:
    """The problem with an English role's arguments, or None.

    It takes only ``ai=``, and that must name a backend
    (``dissyslab.backends.backend_names``, which includes any registered
    through ``DSL_BACKEND_MODULE``).
    """
    import difflib

    from dissyslab.backends import backend_names

    others = [k for k in decl.args if k != "ai"]
    if others:
        return (
            f"line {decl.line}: an English role takes only ai=, not "
            f"{', '.join(others)}. See `dsl grammar roles`."
        )
    ai = decl.args.get("ai")
    if ai is None:
        return None
    names = backend_names()
    if not isinstance(ai, str) or ai.lower() not in names:
        near = difflib.get_close_matches(str(ai).lower(), names, n=1)
        hint = f" Did you mean {near[0]!r}?" if near else ""
        return (
            f"line {decl.line}: ai={ai!r} is not a model backend.{hint} "
            "docs/LANGUAGE_MODELS.md lists them."
        )
    return None


def _role(decl: Declaration, found: Found, office: OfficeFile) -> Agent:
    assert found.path is not None
    fm = read_front_matter(found.path)
    args: dict[str, Any] = dict(decl.args)
    # The refused outbox exists only where the office wires it.
    refused = any(c.sender.name == decl.name and c.sender.port == REFUSED
                  for c in office.connections)
    if found.language == "english":
        problem = english_args_problem(decl)
        if problem:
            raise BuildError(problem)
        return role_agent(decl.name, english_call(fm, ai=args.get("ai")), fm, refused)
    instance = python_instance(found.path, fm, args)
    if not callable(instance):
        raise BuildError(f"line {decl.line}: {found.path.name}'s class has no __call__.")
    return role_agent(decl.name, instance, fm, refused)


def _router(decl: Declaration, office: OfficeFile) -> Agent:
    """A router; its outboxes are the values its connections name (spec 5)."""
    args = dict(decl.args)
    on = args.pop("on", None)
    if not isinstance(on, str) or not on:
        raise BuildError(
            f"line {decl.line}: every router names its field: {decl.name}: router(on=\"...\")."
        )
    if args:
        raise BuildError(f"line {decl.line}: a router takes only on=, not {', '.join(args)}.")
    outboxes: list[str] = []
    for c in office.connections:
        if c.sender.name != decl.name:
            continue
        if c.sender.port is None:
            raise BuildError(
                f"line {c.line}: a router's outboxes are named by values: write "
                f"{decl.name}.<value> -> {c.receiver}."
            )
        if c.sender.port not in outboxes:
            outboxes.append(c.sender.port)
    if not outboxes:
        raise BuildError(f"line {decl.line}: router {decl.name} sends nowhere.")
    return RouterAgent(name=decl.name, on=on, outboxes=outboxes)


def _gate(decl: Declaration) -> Agent:
    """A gate (spec 6): admits one item from ``in``, then waits for ``done``.

    The runtime's existing ``Gate`` coordinator, unchanged; it already
    tells the termination detector which inbox it is waiting on.
    """
    from dissyslab.blocks.gate import Gate

    if decl.args:
        raise BuildError(f"line {decl.line}: a gate takes no arguments.")
    gate: Agent = Gate(name=decl.name)
    return gate


def _alarm(decl: Declaration, office: OfficeFile) -> Agent:
    """An alarm: one agent's private clock (:mod:`dissyslab.blocks.alarm`).

    ``{"wake_me_in": s}`` in; ``{"type": "wake_up", ...}`` out, ``s``
    seconds later. It belongs to one agent, so it has exactly one
    connection in and one out. It reports itself busy while a timer is
    set, so an office does not end while a wake-up is owed. The runtime's
    ``Alarm``, unchanged.
    """
    from dissyslab.blocks.alarm import Alarm

    args = dict(decl.args)
    max_wait = args.pop("max_wait", 3600)
    if args:
        raise BuildError(f"line {decl.line}: an alarm takes only max_wait=, not {', '.join(args)}.")
    if isinstance(max_wait, bool) or not isinstance(max_wait, (int, float)) or max_wait <= 0:
        raise BuildError(f"line {decl.line}: max_wait= is a number of seconds, more than 0.")
    ins = [c for c in office.connections if c.receiver.name == decl.name]
    outs = [c for c in office.connections if c.sender.name == decl.name]
    if len(ins) != 1 or len(outs) != 1:
        raise BuildError(
            f"line {decl.line}: alarm {decl.name} belongs to one agent: it needs exactly one "
            f"connection in and one out; it has {len(ins)} in and {len(outs)} out."
        )
    alarm: Agent = Alarm(name=decl.name, max_wait=max_wait)
    return alarm


def _synchronizer(decl: Declaration, office: OfficeFile) -> Agent:
    """A keyed synchronizer (spec 6); its inboxes are the names its connections use."""
    args = dict(decl.args)
    on = args.pop("on", None)
    collect = args.pop("collect", None)
    if not isinstance(on, str) or not on:
        raise BuildError(
            f"line {decl.line}: every synchronizer names its key: "
            f"{decl.name}: synchronizer(on=\"...\")."
        )
    if collect is not None and not isinstance(collect, str):
        raise BuildError(f"line {decl.line}: collect= is the name of a field, in quotes.")
    if args:
        raise BuildError(
            f"line {decl.line}: a synchronizer takes on= and collect=, not {', '.join(args)}."
        )
    for c in office.connections:
        if c.receiver.name == decl.name and c.receiver.port is None:
            raise BuildError(
                f"line {c.line}: a synchronizer's inboxes are named by its connections: "
                f"write {c.sender} -> {decl.name}.<inbox>."
            )
    inboxes = office.inboxes_of(decl.name)
    if len(inboxes) < 2:
        raise BuildError(
            f"line {decl.line}: synchronizer {decl.name} needs at least two inboxes; "
            f"it has {', '.join(inboxes) or 'none'}."
        )
    return SynchronizerAgent(name=decl.name, on=on, inboxes=inboxes, collect=collect)


def _agent(decl: Declaration, found: Found, office: OfficeFile) -> Agent:
    if found.origin == "reserved":
        if found.kind == "router":
            return _router(decl, office)
        if found.kind == "gate":
            return _gate(decl)
        if found.kind == "alarm":
            return _alarm(decl, office)
        if found.kind == "synchronizer":
            return _synchronizer(decl, office)
        if found.kind == "unassigned":
            raise BuildError(
                f"line {decl.line}: {decl.name} is unassigned; a draft office can be "
                "checked and drawn, but not run. Give it a role first."
            )
        raise BuildError(f"line {decl.line}: {found.kind} is not built yet (Phase 3).")
    return _role(decl, found, office)


# ── Connections ────────────────────────────────────────────────────────────


#: Inboxes by kind, as written in the office file -> the runtime's name.
#: Anything not listed has the one inbox ``in``.
INBOXES: dict[str, dict[str, str]] = {
    "gate": {"in": RUNTIME_IN, "done": "done"},
}


#: The runtime's name for the outside of a network, in a nested office.
EXTERNAL = "external"


@dataclass
class _Ports:
    """What the connections of one office may name, beyond ``in`` and ``out``."""

    found: dict[str, Found]
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    #: For each nested office used as an agent: (its inputs, its outputs).
    nested: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = field(default_factory=dict)
    #: Agents that play a role: each may also have the outbox ``refused``.
    roles: frozenset[str] = frozenset()


#: What a whiteboard member sends its role.
MEMBER_ROLE_IN = ("initial", "board", "last_note")


def member_role_problems(office: OfficeFile, found: dict[str, Found]) -> list[str]:
    """A whiteboard member's role must take what the member sends it and
    return ``post (yes | no)``.

    Lab 2 review, 8 Dec 2026: a student's role whose ``out:`` left out
    ``post`` passed ``dsl check``; its member could not read the reply,
    never spoke again, the board never terminated, and the run went on
    until Ctrl-C with ``report.jsonl`` empty.
    """
    members = {d.name for d in office.agents if d.kind == "whiteboard_member"}
    problems: list[str] = []
    for c in office.connections:
        if c.receiver.name not in members:
            continue
        f = found.get(c.sender.name)
        if f is None or f.path is None or f.language is None:
            continue  # the member's own router or alarm, or reported elsewhere
        try:
            fm = read_front_matter(f.path)
        except Exception:
            continue  # a front-matter error is reported on its own
        where = f"line {c.line}: {f.path.name}, the role of whiteboard member {c.receiver.name},"
        post = [x for x in fm.outputs or () if x.name == "post"]
        if fm.outputs is None and f.language == "english":
            problems.append(f"{where} has no out: line. It must return post (yes | no) "
                            "and the note's fields, e.g. "
                            "out: post (yes | no), note (text, at most 600 chars)")
        elif fm.outputs is not None and not post:
            problems.append(f"{where} does not return post. Start its out: line with "
                            "post (yes | no): the member writes the note only when post is yes.")
        elif post and set(post[0].values) != {"yes", "no"}:
            problems.append(f"{where} declares post without its values. "
                            "Write post (yes | no).")
        extra = [x for x in fm.inputs or () if x not in MEMBER_ROLE_IN]
        if extra:
            problems.append(f"{where} expects {', '.join(extra)} in its in: line, but a member "
                            f"sends its role only {', '.join(MEMBER_ROLE_IN)}.")
    return problems


def role_names(office: OfficeFile, found: dict[str, Found]) -> frozenset[str]:
    """The agents of ``office`` that play a role (not a router, coordinator or office)."""
    return frozenset(d.name for d in office.agents
                     if d.name in found and found[d.name].origin != "reserved"
                     and found[d.name].kind != "office")


def _sender(c: Connection, p: _Ports) -> tuple[str, str]:
    name, port = c.sender.name, c.sender.port
    if name in p.inputs:  # inside a nested office, an input acts as a source (spec 3.4)
        if port not in (None, "out"):
            raise BuildError(f"line {c.line}: input {name} has one outbox, out.")
        return EXTERNAL, name
    if name in p.nested:
        outs = p.nested[name][1]
        if port not in outs:
            raise BuildError(
                f"line {c.line}: office {name}'s outputs are {', '.join(outs) or 'none'}; "
                f"write {name}.<output> -> {c.receiver}. See `dsl grammar`, Nested offices."
            )
        return name, port
    found = p.found[name]
    if found.kind == "router":
        return name, port or ""  # _router has already required a value
    if port in (None, "out"):
        return name, RUNTIME_OUT
    if port == REFUSED and name in p.roles:
        return name, REFUSED  # where a refusal goes, instead of stopping the office
    raise BuildError(
        f"line {c.line}: {name} has one outbox, out; it has no {port!r}. See `dsl grammar`, Ports."
    )


def _receiver(c: Connection, p: _Ports) -> tuple[str, str]:
    name, port = c.receiver.name, c.receiver.port
    if name in p.outputs:  # inside a nested office, an output acts as a sink (spec 3.4)
        if port not in (None, "in"):
            raise BuildError(f"line {c.line}: output {name} has one inbox, in.")
        return EXTERNAL, name
    if name in p.nested:
        ins = p.nested[name][0]
        if port not in ins:
            raise BuildError(
                f"line {c.line}: office {name}'s inputs are {', '.join(ins) or 'none'}; "
                f"write {c.sender} -> {name}.<input>. See `dsl grammar`, Nested offices."
            )
        return name, port
    found = p.found[name]
    written_in = port or "in"
    if found.kind == "synchronizer":
        return name, written_in
    inboxes = INBOXES.get(found.kind, {"in": RUNTIME_IN}) if found.origin == "reserved" \
        else {"in": RUNTIME_IN}
    if written_in not in inboxes:
        names = " and ".join(inboxes)
        raise BuildError(
            f"line {c.line}: {name} has inbox{'es' if len(inboxes) > 1 else ''} "
            f"{names}; it has no {written_in!r}. See `dsl grammar`, Ports."
        )
    return name, inboxes[written_in]


def _runtime_connection(c: Connection, p: _Ports) -> tuple[str, str, str, str]:
    """One arrow as the runtime's (sender, outbox, receiver, inbox).

    A router's outbox is the value after the dot; every other agent has
    one outbox, ``out``. A receiver's inboxes are ``in``, or for a gate
    ``in`` and ``done``, or for a synchronizer the names its connections
    use. A nested office's ports are its declared inputs and outputs, and
    inside it those act as a source and a sink. A port that does not
    exist is an error naming the arrow (spec 3.3, 3.4).
    """
    return _sender(c, p) + _receiver(c, p)


# ── The office ─────────────────────────────────────────────────────────────


def _nested_office(
    decl: Declaration, office_dir: Path, stack: tuple[Path, ...]
) -> Network:
    """``name: office(path="...")``: build the office in that folder. See `dsl grammar`, Nested offices."""
    args = dict(decl.args)
    rel = args.pop("path", None)
    if not isinstance(rel, str) or args:
        raise BuildError(
            f"line {decl.line}: a nested office is {decl.name}: office(path=\"<folder>\")."
        )
    sub_dir = (office_dir / rel).resolve()
    if not (sub_dir / "office.md").is_file():
        raise BuildError(f"line {decl.line}: there is no office.md in {sub_dir}.")
    if sub_dir in stack:
        raise BuildError(f"line {decl.line}: {sub_dir.name} contains itself.")
    with inside(sub_dir):
        sub = parse_office_file(sub_dir / "office.md")
        if not sub.inputs and not sub.outputs:
            raise BuildError(
                f"line {decl.line}: {sub_dir.name} has no inputs: or outputs:, so it "
                "cannot be part of another office."
            )
        return build_network(sub, sub_dir, name=decl.name, stack=stack + (sub_dir,))


def build_network(
    office: OfficeFile,
    office_dir: Path,
    *,
    name: str | None = None,
    stack: tuple[Path, ...] = (),
) -> Network:
    """Build the runtime network for a parsed office (and the offices it nests)."""
    found, problems = resolve_office(office, office_dir)
    if problems:
        raise BuildError("\n".join(f"line {p.line}: {p.message}" for p in problems))
    drafts = [d for d in office.agents if found[d.name].kind == "unassigned"]
    if drafts:
        # Refused before anything is built: a draft is not run, so no
        # source should open a file or a feed on its way to being refused.
        raise BuildError("\n".join(
            f"line {d.line}: {d.name} is unassigned; a draft office can be "
            "checked and drawn, but not run. Give it a role first." for d in drafts))
    member_problems = member_role_problems(office, found)
    if member_problems:
        raise BuildError("\n".join(member_problems))

    ports = _Ports(found=found, inputs=office.inputs, outputs=office.outputs,
                   roles=role_names(office, found))
    blocks: dict[str, Agent | Network] = {}
    for decl in office.sources + office.sinks:
        f = found[decl.name]
        blocks[decl.name] = (
            _local_component(decl, f) if f.origin == "local" else _builtin_component(decl)
        )
    for decl in office.agents:
        if found[decl.name].kind == "office":
            sub = _nested_office(decl, office_dir, stack or (office_dir.resolve(),))
            ports.nested[decl.name] = (tuple(sub.inports), tuple(sub.outports))
            blocks[decl.name] = sub
        else:
            blocks[decl.name] = _agent(decl, found[decl.name], office)

    connections = [_runtime_connection(c, ports) for c in office.connections]
    return Network(
        name=name or office_dir.name,
        blocks=blocks,
        connections=connections,
        inports=list(office.inputs),
        outports=list(office.outputs),
    )


@contextmanager
def inside(office_dir: Path) -> Iterator[None]:
    """Work from inside the office folder, so relative paths mean what they say."""
    before = os.getcwd()
    os.chdir(office_dir)
    try:
        yield
    finally:
        os.chdir(before)


def build_office(office_dir: Path) -> Network:
    """Parse, resolve and build the office in ``office_dir``.

    Built from inside the folder: a component that opens
    ``path="articles.jsonl"`` opens the office's own file.
    """
    office_dir = office_dir.resolve()
    with inside(office_dir):
        office = load_office(office_dir)
        if office.inputs or office.outputs:
            raise BuildError(
                f"{office_dir.name} has inputs: or outputs:, so it is meant to sit inside "
                "another office (name: office(path=...)); run that office instead."
            )
        return build_network(office, office_dir)


#: The exit status of a run stopped with Ctrl-C (128 + SIGINT, by convention).
STOPPED = 130


def _counts(network: Network) -> tuple[int, int, bool]:
    """(messages sent, messages received, every inbox empty), across the office.

    Only inboxes: a source's operating-system queue is not one, and a
    finished source never reads it, so a stop request left there stays.
    """
    from dissyslab.runtime.agent import Agent as _Agent

    sent = received = 0
    empty = True
    for agent in network.agents.values():
        sent += sum(getattr(agent, "sent", {}).values())
        received += sum(getattr(agent, "received", {}).values())
        for port, q in getattr(agent, "in_q", {}).items():
            if port != _Agent._OS_PORT_NAME and q is not None and not q.empty():
                empty = False
    return sent, received, empty


def _stop_after_refusal(network: Network, *, settle: float = 0.25, limit: float = 10.0) -> None:
    """Stop the office after a refusal, without losing work already done.

    Roles have stopped already (``Refusals.halted``). Here: (1) the
    termination detector is stopped, so a coordinator left holding the
    refused item -- a gate waiting for ``done`` -- is not reported as a
    stall: the office did not stall, it was stopped; (2) sources stop;
    (3) we wait until every inbox is empty and the counts have not moved
    for ``settle`` seconds, so a message already past every role reaches
    its sink; (4) everything is stopped, without waiting (this runs on an
    agent's side and must not join that agent's thread).

    Stopping every queue at once, without (3), lost such a message
    whenever it was between two agents at that instant: the sink's
    shutdown arrived ahead of it.
    """
    import time

    from dissyslab.runtime.agent import Agent as _Agent
    from dissyslab.runtime.messages import _Shutdown

    if network._os_agent is not None:
        network._os_agent.request_stop()
    for agent in network.agents.values():
        os_q = agent.in_q.get(_Agent._OS_PORT_NAME)
        if os_q is not None:
            os_q.put(_Shutdown())
    deadline = time.time() + limit
    last = _counts(network)
    quiet_since = time.time()
    while time.time() < deadline:
        time.sleep(0.02)
        now = _counts(network)
        if now != last or not now[2]:
            last, quiet_since = now, time.time()
        elif time.time() - quiet_since >= settle:
            break
    network._stop_all_agents(grace=0)


def _stop_on_refusal(network: Network, office_dir: Path) -> Any:
    """Give every role and every sink with a contract the run's ``Refusals``."""
    from dissyslab.agents.checked_sink import CheckedSink
    from dissyslab.agents.refusals import RECORD, Refusals
    from dissyslab.agents.role_agent import RoleAgent

    refusals = Refusals(office_dir / RECORD, stop=lambda: _stop_after_refusal(network))
    if not network.compiled:
        network.compile()  # fills network.agents, nested offices included; run_network skips it
    for agent in network.agents.values():
        if isinstance(agent, (RoleAgent, CheckedSink)):
            agent.refusals = refusals
    return refusals


def run_office(office_dir: Path) -> int:
    """Build and run the office from inside its folder; return the exit code.

    An office with a live source (a news feed, a webhook, a mailbox) runs
    until it is stopped. Ctrl-C stops it: every agent is asked to stop, the
    run summary is printed (when ``DSL_RUN_SUMMARY`` is set, as ``dsl run``
    sets it), and ``STOPPED`` is returned. Agents still busy -- a source in
    the middle of a network call cannot notice a stop request -- are named.
    The caller must not wait for their threads: ``dsl run`` exits at once.

    A contract refusal stops the office the same way, by itself
    (:mod:`dissyslab.agents.refusals`): the summary ends with a line naming
    the agent and the reason, the refusal is in ``refused.jsonl``, and the
    exit code is 1.
    """
    office_dir = office_dir.resolve()
    with inside(office_dir):
        network = build_office(office_dir)
        refusals = _stop_on_refusal(network, office_dir)
        try:
            code = network.run_network()
            for agent, count in sorted(refusals.routed.items()):
                short = agent.rsplit("::", 1)[-1]
                print(f"\n  note: {agent} refused {count} message(s) and sent them to "
                      f"{short}.refused; see {office_dir.name}/refused.jsonl.",
                      file=sys.stderr, flush=True)
            if refusals.first is not None:
                agent, reason = refusals.first
                print(f"\n  Stopped: {agent} refused a message, so the office stopped.\n"
                      f"    {reason}\n"
                      f"    Recorded in {office_dir.name}/refused.jsonl.",
                      file=sys.stderr, flush=True)
                return 1
            return code
        except KeyboardInterrupt:
            print("\nStopped (Ctrl-C).", file=sys.stderr, flush=True)
            still_running = network._stop_all_agents()
            if os.environ.get("DSL_RUN_SUMMARY"):
                network.print_run_summary()
            if still_running:
                names = ", ".join(t.name.replace("_thread", "") for t in still_running)
                print(f"  (still busy when stopped: {names})", file=sys.stderr)
            return STOPPED
