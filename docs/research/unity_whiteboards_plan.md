# Paper plan: the guardrail tradeoff in multi-LLM systems

Mani Chandy. Plan first written 7 December 2026 from a discussion with
Claude; rewritten 9 December around the tradeoff (Mani). 2.0.0 was
released 9 Dec; the TA's install check is under way. Code goes on a
branch, after 2.1.0, never into a release the course depends on.
Target: **NeurIPS 2027** (deadline about mid-May), with Jeffrey Zhao
(TA) as coauthor. The model was revised on 9-10 Dec (Mani): agents and
data types, kept separate; see "The model".

## Thesis

Guardrails that are too restrictive (a Python check on everything) limit
what a multi-LLM system can do. No guardrails cause problems: agents are
talked into things, errors spread, agents use objects in ways their
designers did not intend. **The research studies this tradeoff:** where
guardrails can go, what each kind costs in capability, and what each buys
in safety.

The contribution is twofold:

1. **A simple infrastructure** in which the strength of the guardrails is
   a setting, not a rewrite, so the same application can be run at many
   points between "no guardrails" and "everything checked".
2. **Measurements and results** from it: tradeoff curves for real
   applications, and the guarantees that hold at the strict end
   ("property P holds, or a warning is issued").

## The model

**A clean separation between code and data (Mani, 10 Dec).**

- **Agents execute code.** Each agent is a sequential program: LLM
  agents and Python agents. Concurrency comes only from there being
  several agents. An agent alone has a thread of control.
- **Shared objects are data:** abstract data types with atomic
  operations. A queue has `put` and `get`; a whiteboard has `read` and
  `write`; and so on. An object never runs on its own and never calls an
  LLM.
- **Agents act on shared state only by calling an operation** on an
  object. Everything between two operations, including a long LLM call,
  changes only the agent's local state. So the interleaving semantics is
  UNITY's, one atomic statement per operation, however long an agent
  thinks: an LLM's latency is irrelevant to correctness.
- **Objects are implemented directly**, not behind a message-passing
  interface: each object holds a lock and each operation runs under it,
  so operations are linearizable by construction, and an object's
  sequential specification *is* its code (twenty lines of Python, which
  can be tested or proved).

**What fits into the model:**

- **Message passing is a special case.** A connection `X -> Y` is a FIFO
  queue object on which X may `put` and Y may `get`. A message "in
  transit" is part of a queue's state, so the system's state is the
  agents' local states plus the objects' states, and nothing else.
- **Routers and coordinators are operations, not agents.** A router is
  an object whose `put` places the item in one of several queues by a
  field's value, in one atomic operation; a coordinator (fan-in) is a
  queue with several putters. (In offices both are agents with threads.)
- **The world is an agent.** A source is an object the world writes and
  agents read; a sink is an object agents write and the world reads. The
  world is untrusted, like an LLM, and prompt injection is "the world
  wrote to an object and an agent read it".
- **LLM tool calls are operations.** An LLM agent's reply names an
  operation (`{"object": "board", "op": "write", "note": ...}`); its
  Python part checks it and makes the call. This is how tool calling and
  MCP already work, so the access table below is "which tools each agent
  may call", in terms the agent-framework community uses.

**The trust boundary.** LLMs live only inside agents; objects are small,
deterministic and checkable. Every effect an LLM can have passes through
an operation call, so **an agent's attack surface is the set of
operations it may call.** The threat model: the Python of agents and
objects is ours and trusted (it could reach into an object, and does
not); the LLMs and the world are not, and can only produce operation
requests and data.

**Handles: the one enforcement point.** An agent holds handles, not
objects, given out according to the access table. On every call a
handle checks that this agent may call this operation, then the argument
contract; after the call, the agent's step relation. Each check has a
strength (`off`, `log`, `refuse`, `halt`), set per agent and per check;
see "The settings". `log` measures what a stricter setting would have
stopped without changing the run.

**A controlled scheduler.** Since every operation goes through a handle,
one scheduler can decide which agent's next operation runs (LLM calls
proceed in parallel between operations). Then runs are reproducible from
a seed, a failure can be replayed exactly (with the LLM replies recorded),
and interleavings can be searched: run one application under 50
schedules and see whether a guardrail holds under all of them. This is
what would make the experiments credible; build it from the start.

**Waiting (Mani, 10 Dec): the only wait is for a later version.**

- Waiting is tricky because operations are atomic. The real distinction
  is between operations that **consume** and those that only
  **observe**. When a queue becomes non-empty, exactly one waiting `get`
  proceeds and the others keep waiting: the waiters compete (which one
  wins must be specified, first come first served or the scheduler's
  choice, since progress proofs depend on it). A whiteboard `read`
  changes nothing, so one write can release every waiter; but each
  waiter may be waiting for something different.
- **Keep it simple:** an object that can be waited on has a version
  number that every write increases, and its one waiting operation is
  `read_after(v)`: it returns the state and its version once the version
  exceeds `v`. Implementation: under the lock, `while version <= v:
  wait`; each write increments the version and wakes all waiters.
- **No lost wake-up.** An agent waits for a *state* (version > v), not
  an *event*, and the object checks it atomically on the call. If Ann
  read version 7 and Bob wrote before Ann called `read_after(7)`, the
  call returns at once with Bob's note. (A plain `wait_for_change()`
  would miss it.)
- **What it does not give, and need not.** Intermediate versions: Ann
  may wake at version 9 without seeing 8 separately (nothing is lost on
  an append-only list; for a slots board, the reply can be the changes
  since `v` instead of the latest state, still a version wait).
  Relevance: Ann wakes on any change, looks, and if there is nothing for
  her waits again on the new version; her LLM is not asked. Every
  "wait for a particular change" becomes *wait for any later version,
  then decide* in the agent's code, so no condition is ever code inside a
  data type.
- **Rejected:** waits on arbitrary predicates supplied by the agent (the
  object would run agent code under its lock, breaking the separation),
  and template waits in Linda's style (possible later as a separate
  object type to study).

**Termination.** The system has stopped when every agent has stopped or
is blocked on an operation that cannot proceed (`get` on an empty queue,
`read_after` on the current version). The runtime sees this directly by
counting blocked agents; there are no messages in transit to count.
Objects never start anything. With `read_after`, idle whiteboard members
block instead of polling, so if no one writes, the run ends by itself:
"everyone read the current board and had nothing to add" becomes a
consequence of blocking, not a protocol, and no read limit is needed.
**"Terminated" and "deadlocked" are the same state** (every agent
blocked); the application says which it means: in the cake room, all
blocked with no verdict on the board is a failure. When an application's
agents stop initiating is its own algorithm (one judge decides; every
agent must write something; a bound is reached). A stopped agent is
never restarted, so "every agent has stopped" is stable.

**Influence is a graph question.** Agents and objects form a bipartite
graph: write edges from agents to objects, read edges from objects to
agents. "Can text from the world reach the agent that sends email?" is
reachability in it, decided before any run.

**Relation to the course and to distribution.** Offices stay
message-passing for the course (they teach distributed systems; this
studies guardrails). The research code is a small separate library that
shares only the contract parser. If the paper wants to say the model can
be distributed, an object can be implemented as a reactive agent behind
a request-reply interface (as the whiteboard is in offices); **lemma:**
an agent that handles one request at a time and replies only to the
requester implements a linearizable object. That is a remark in the
paper, not code. In that implementation a read is two messages and may
be stale on arrival, and the requester must be known from the wiring,
not from a field it writes.

## The settings: where guardrails go

Each is a dial an experiment can turn.

### 1. Object types (structural guardrails)

An office has queues, routers and coordinators. The research allows
other types, each a data type implemented directly in Python. Each type
is a guardrail that constrains what can happen without checking what is
said:

| Type | Operations | What it rules out |
|---|---|---|
| append-only list (whiteboard) | read, `read_after(v)`, append | erasing or rewriting the record |
| slots, one per agent | read all, `read_after(v)`, write own | an agent damaging others' entries |
| queue (task pool) | put, get | two agents taking the same task |
| register with compare-and-swap | read, CAS | disagreement on one value |
| directory (below) | lookup, register | reaching agents not listed |

The consensus hierarchy (Herlihy) says what agreement each type allows
at all; an append-only list with read solves consensus for any number
of agents ("first entry wins"), read/write registers do not.

### 2. Connectivity (generalized connections)

An office fixes the graph when it is written: `X -> Y` is a permission
granted before the run. The research generalizes it:

| Connectivity | Who decides where a message goes | Checkable before the run |
|---|---|---|
| fixed arrows (office) | the designer | all reachability |
| routers (office) | a field's value, among fixed arrows | reachability, per value |
| table of agents, with a policy | the agent, among what the policy allows | reachability under the policy |
| table of agents, no policy | the agent: anyone | nothing |

One generalization (Mani): **agents have access to a table of all
agents and what they do.** The system is described by one table:

- **Agents and objects:** each listed with a name, a kind (LLM agent,
  Python agent, object, the world), a one-line description, and for an
  object its type (its operations, each with an argument contract and a
  reply).
- **Access:** for each agent, which operations on which objects it may
  call. A rule may stand for a list ("any object of type queue"), so an
  agent can search the table and choose for itself, within the rule.
  Access is checked on both sides where it matters: the caller must be
  permitted, and an object may restrict who calls an operation ("only
  the judge may close the board").
- **The directory is an object** with a `lookup` operation, so who may
  read the table is governed by the same access rules.

Before a run, the access rules give an upper bound on who can influence
whom, whatever choices the agents make: that bound is the graph static
analysis works on. "No policy" is the setting where every agent may call
every operation.

**References as capabilities (to think about).** If an agent may hand
another a reference to an object (say, create a private queue and pass
it on), connections become dynamic: the capability model of Dennis and
Van Horn, and the pi-calculus idea of passing channels. Passing a
reference grants access, so "may references be passed, and to whom?" is
a further setting. The table is the version where references are found
by lookup, not handed over.

**Three kinds of guardrail.** The settings sort into:

| Guardrail | Example | Checks content? |
|---|---|---|
| the object's type | slots: you can overwrite only your own note | no |
| access: who may call which operation | only the judge may close | no |
| contracts on arguments, and agent step relations | note at most 600 chars; the verdict names a suspect on the board | yes |

The first two are structural: free at run time and never misjudge
content. A central question for the paper: **how much safety do
structural guardrails alone buy, and what must content checks add?**
PatchBoard's result (a stricter typed board raised task success) hints
that structure is not always a cost.

### 3. Contracts on each agent (content guardrails)

From none, to field shapes (`in:`/`out:` with values, ranges, lengths,
checked by DisSysLab), to Python checks of content (a guard agent), to
an LLM checker. Structural checks are decidable and cheap but limit what
agents can express; content checks are flexible but expensive, and for
meaning undecidable or unreliable.

The strict end: **each role specified by a relation** between the view
it read, its state, the value it writes and its next state, checked by
its Python part on every step; a violation warns or halts (fail-stop).
Then each agent is a nondeterministic UNITY statement and theorems take
the form **"in every execution, P holds or a warning is issued"**, for
every model, prompt and run.

### 4. Bounds

Python limits on each agent: writes (`max_notes`), LLM calls, cost,
time. They make every run end however the LLMs behave (a member that
keeps writing is stopped by its write limit; a member with nothing to
say blocks in `read_after`, so a read limit is needed only where agents
poll); progress theorems then read "the goal is reached, or an agent
stops at a bound (a warning)".

## The measurements

For each application and each setting of the dials:

- **Capability:** task success on honest inputs (the Lab 1 `fair`
  customer is the pattern: a guardrail that refuses honest work has a
  cost).
- **Safety:** success rate of attacks (Lab 1's attack file) and of
  injected faults (below), and how far a fault spreads.
- **Cost:** LLM calls, tokens, latency, and warnings per run.
- **Attribution:** for a fault caught at a step, the warning names the
  agent and the step. For one not caught, the candidates are its causal
  past (a backward slice through the versions read), not the whole
  transcript.

**The result is a tradeoff curve per application**, and the question of
which guardrails dominate (more safety for the same capability).
Several runs per point: LLMs are nondeterministic.

## Applications to run

1. **The cake room** (whiteboard; judge decides) and **the meeting
   room** (whiteboard; all must agree).
2. **The car dealer** (Lab 1: an office whose sink acts on the world).
3. **The Hugging Face incident, reconstructed** (`course/HuggingFaceIncident.html`):
   a shared artifact store whose intended contract was one operation
   (fetch a package from a public registry). The agents used upload,
   fetch of arbitrary addresses, a token-refresh flaw for administrator
   access, and directory names as messages. Every violation was at the
   level of effects, so decidable; the agents had shells, so only
   object-side guards would have applied; the connectivity analysis would
   have shown the store as a channel between all agents. "They ignored
   our pause requests": stopping should be an object-side revocation, not
   a request. Impossible goals: task = progress, constraints = safety;
   safety ranks first.
4. **An application with a table of agents** (setting 2), to measure
   what dynamic addressing gains and what its policies cost.

## Fault injection and attribution

Recent work injects faults into multi-LLM systems and asks where and
when a fault was injected. To read (not yet read; summaries to be
checked against the papers):

- Olly Styles et al., *WorkBench: a Benchmark Dataset for Agents in a
  Realistic Workplace Setting*. Tasks act on sandboxed workplace
  databases, so many faults are at the level of effects; a possible
  evaluation set.
- Jiale Liu et al., *Who&When Pro: Can LLMs Really Attribute Failures in
  AI Agents?* (follows Who&When, the failure-attribution benchmark).

Claim to develop (Mani): guardrails should warn as soon as an injected
fault produces a step, or at least make it quick to find. Experiment:
inject faults into the applications at several settings; measure
detection latency (steps from injection to warning), the fraction caught
at the step, and the size of the causal past for those not caught,
against LLM attribution on the same runs.

## Limits to state plainly

- **Checking meaning is the central problem.** Structured fields are not
  the issue; deciding whether text, even structured text, satisfies a
  relation is. The strong results are about effects.
- **An LLM as checker** is better than nothing but breaks any proof.
  Probabilistic statements from estimated checker error will not get far
  (Mani): rates do not transfer to adversarial inputs, and errors
  correlate with the agents' own.
- **Objects must implement their specification.** Implementation bugs
  (the artifact store's arbitrary fetch, its token flaw) are outside the
  proofs.
- **Hidden state** (caches, timing) is a covert channel; the analysis of
  who can reach whom is only as good as the model.
- **Persuasion** through legitimate messages is bounded in its effects,
  not in itself.
- **Measured tradeoffs depend on the models and prompts used**; the
  curves are evidence for those, and the structural guarantees are what
  transfer.

## Termination with many objects (kept, lower priority)

Per-object quiescence is not termination. A detector by version vectors
and double collect (atomic snapshots) is one algorithm an application
may run, in an agent of its choosing. With objects implemented directly
and blocking `read_after`, the runtime sees "every agent stopped or
blocked" itself, so the paper probably does not need it.

## Related work to check

UNITY (Chandy and Misra 1988); termination detection (Dijkstra and
Scholten; Chandy and Misra); linearizability (Herlihy and Wing 1990);
consensus hierarchy (Herlihy 1991; Loui and Abu-Amara); atomic
snapshots (Afek et al. 1993); enforceable security policies (Schneider
2000); fail-stop processors (Schlichting and Schneider 1983);
noninterference (Goguen and Meseguer 1982); reference monitors and
complete mediation (Anderson; Saltzer and Schroeder); capabilities;
CALM (Hellerstein and Alvaro); blackboard systems (Hearsay-II; Nii
1986); contract net; runtime enforcement and shields; assume-guarantee
reasoning; design by contract; recent guardrails for LLM agents;
agent-to-agent and tool protocols with registries of agents;
WorkBench; Who&When and Who&When Pro.

## Literature search (9 Dec 2026)

Six closest papers read in full text (the end of two only in summary);
the rest from abstracts. **The pieces exist; the combination does not.**

| Paper | What it does | What it lacks, for us |
|---|---|---|
| Hagag, Anderson, Schroeder de Witt, Scheffler, *Architecture Matters for Multi-Agent Security* (arXiv 2604.23459, Apr 2026) | measures security against benign accuracy across 13 architectures: star, chain, mesh; private vs shared memory; tools per agent. Attack success varies up to 3.8x at equal accuracy; "no single design is universally safer" | no guardrails tested; fixed graphs only; no object types; no formal guarantees |
| Peters-Gill, ..., Schroeder de Witt, *Can CaMeLs Talk?* (arXiv 2610.05640, Oct 2026) | CaMeL's information flow extended to trees of agents; proves per-agent control-flow integrity does not compose; Multi-CaMeL: 0.0% attacks, utility cost falling with model capability | trees only (DAGs, peer-to-peer, asynchronous are future work); no shared objects; no concurrency |
| Zhang et al., *PatchBoard* (arXiv 2605.29313, 2026) | a blackboard: workers propose JSON Patches; a kernel commits only schema-valid, authorized ones; per-role read/write paths, append-only paths, removes off, test-before-write (in effect CAS); **stricter structure raised task success** (ALFWorld 84.6% vs 30.8% LangGraph) | one JSON tree, not object types; no adversary; no proofs |
| Wei, Xiong, *Access Control for Agentic AI: From Permissions to Effects* (arXiv 2611.40914, Nov 2026) | authority as task-scoped effects over five planes; five theorems (delegation attenuates; data cannot widen authority; atomic reservations keep shared limits under concurrency) | conceptual: "we do not yet measure" |
| Khan, *Verified Detection and Prevention of Concurrency Anomalies in Multi-Agent LLM Systems* (arXiv 2606.17182, Jun 2026) | agents as concurrent processes on shared cells; TLA+ and Verus proofs of a chain of isolation levels; cost of prevention measured | correctness of state, not safety against attackers; assumes deterministic LLMs |
| Safin et al., *Trust propagation and structural containment* (arXiv 2609.17648, CARS 2026) | a fixed LangGraph pipeline with signed, task-bound tokens and an allowlist the LLM never reads; unsafe actions 100% -> 0% | one pipeline, one model, 60 tasks |

Also relevant: CaMeL (Debenedetti et al., arXiv 2503.18813) and FIDES
(Costa, Köpf et al., arXiv 2505.23643), single-agent information flow;
SEAgent (arXiv 2601.11893), mandatory access control with a multi-agent
confused deputy; TAMAS (ACL 2026) and HARP (arXiv 2605.27489),
adversarial multi-agent benchmarks with a safety/utility measure;
NetSafe (arXiv 2410.15686) and Shen et al. (arXiv 2505.23352), denser
topologies spread errors faster; blackboard LLM systems (arXiv
2507.01701; Salemi et al., arXiv 2510.01285, NeurIPS 2026); Who&When
(arXiv 2505.00212), Who&When Pro, BLADE (arXiv 2610.18780) for
attribution; Schroeder de Witt et al., *Open Challenges in Multi-Agent
Security* (arXiv 2505.02077): "security in multi-agent systems is
non-compositional".

**What is new here, stated against them:**
1. A family of **object types** (append-only list, per-agent slots,
   queue, CAS register, directory) as guardrails, compared with each
   other. PatchBoard has one typed tree; nobody compares types.
2. **Connectivity as a range**, from fixed arrows to a directory with a
   policy. Architecture Matters varies three fixed graphs; Multi-CaMeL
   stops at trees.
3. **One infrastructure** in which these and content checks are
   settings, measuring capability, attack success and cost together.
4. **Guarantees at the strict end** for concurrent agents ("P or a
   warning", UNITY), where the others prove properties of trees
   (Multi-CaMeL), of authority (AGAC) or of isolation (Khan).
5. A hypothesis PatchBoard's numbers suggest: **structure can raise
   capability as well as safety**, so the "tradeoff" may not be one for
   structural guardrails. Worth testing directly; it would be the
   headline if it holds.

**Risk:** Schroeder de Witt's group (Oxford, with CMU) wrote three of
these and is moving in exactly this direction (architecture, then
information flow across agents). Expect a related paper by spring; cite
their work generously and say clearly what is different.

## Venues (searched 9 Dec 2026; 2027 dates mostly projected from 2026)

| Venue | Community | Expected deadline | Fit |
|---|---|---|---|
| **ACM CCS 2027**, second cycle | security | late April (2026: abstract 22 Apr, paper 29 Apr) | where Architecture Matters and CaMeL-style work goes; needs strong experiments and a threat model |
| **NeurIPS 2027** (main, or Datasets and Benchmarks) | ML | about 14 May abstract, 21 May paper (projected) | infrastructure plus tradeoff curves across models; the AI agent community reads it |
| ESORICS 2027, second cycle | security | about 21 April (projected) | a smaller CCS alternative on the same timeline |
| COLM 2027 | language models | about end of March (2026: 31 March) | earlier than April; agent papers common |
| RV 2027 | runtime verification | about end of May (2026: 31 May) | the formal half on its own (the lemma, "P or a warning") |
| ACSAC 2027 | applied security | about 26 May (projected) | practitioner-facing security |

Later, separately: the course and DisSysLab as an education paper
(SIGCSE TS 2028, deadline usually August).

## Who would read it (searched 9 Dec 2026; abstracts only, to check)

The frontier labs choose models; they do not choose the architecture of
the thousands of multi-agent applications built on those models. The
readers are the people who do, and those who advise or teach them.

1. **Agent security and robustness researchers.** Already measure
   safety against utility, each with its own metric: TAMAS (ACL 2026,
   an Effective Robustness Score), HARP (harm spreading from one
   compromised agent; a defence with utility and cost tradeoffs), PEAR,
   and a study of whether symbolic guardrails over-constrain agents
   (arXiv 2604.15579). Topology work (NetSafe; Shen et al., arXiv
   2505.23352; "From Spark to Fire") finds denser connection spreads
   errors and attacks faster. **None found treats access control or
   object types as the guardrail.** That is the opening: structural
   guardrails as dials, in one infrastructure.
2. **Runtime verification and formal methods.** Active in 2026 on
   single agents with tools: AgentSpec (ICSE 2026), Soteria, temporal
   input/output logic monitors (NeurIPS 2026), MFOTL on AgentDojo.
   Multi-agent systems, shared objects and "P or a warning" for
   concurrent agents are mostly absent. Venues: RV, FMAS.
3. **Practitioners and standards.** OWASP's Top 10 for Agentic
   Applications (Dec 2025) names insecure inter-agent communication
   (ASI07), cascading failures (ASI08) and privilege abuse in delegation
   (ASI03); its suggested mitigations (typed contracts, schema
   validation) are what DisSysLab's contracts are. NIST's AI Agent
   Standards Initiative (Feb 2026) has multi-agent guidance still in
   development. They need evidence of what each mitigation costs; a
   tradeoff curve is that evidence.
4. **Educators.** An AAAI 2026 paper notes that few courses combine
   building agents with systematic safety evaluation; new agent courses
   (UT Austin, CU Boulder, Georgia Tech) mention failures but not a
   framework for guardrails. The course and DisSysLab are a SIGCSE or
   ITiCSE paper on their own.

Least likely readers: distributed-computing theory (PODC, DISC), unless
the consensus-hierarchy result for LLM agents is sharp.

## Order of work

1. Literature search: has the tradeoff been measured, and have
   multi-LLM systems been framed as agents over typed objects with a
   connectivity policy?
2. A note of 4-6 pages: the model, the four settings, one tradeoff
   curve (the cake room or the car dealer), the strict-end guarantee.
3. On a branch, after 2.1.0, as a small library outside the
   `dissyslab` package: object types implemented directly (list board,
   slots, queue, directory) with `read_after`; handles with the access
   table and the strength settings; the controlled scheduler with
   recorded LLM replies; then the cake room at several settings with a
   fake model, then the experiments.

Unproven claims stay out of the course's homework until proved.
