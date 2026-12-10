# Paper plan: the guardrail tradeoff in multi-LLM systems

Mani Chandy. Plan first written 7 December 2026 from a discussion with
Claude; rewritten 9 December around the tradeoff (Mani). 2.0.0 was
released 9 Dec; the TA's install check is under way. Code goes on a
branch, after 2.1.0, never into a release the course depends on.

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

- **An application is a set of sequential agents connected by
  channels:** an office. Each agent handles one message at a time.
  Concurrency comes only from there being several agents.
- **Active and passive are states, not kinds.** As in the classic
  termination-detection model, an agent is active or passive; a passive
  agent becomes active only on receiving a message. Only sources, alarms
  and the agents that receive the start signal can begin activity
  unprompted.
- **A shared object is a reactive agent:** passive until a request
  arrives, it handles the request in one step, replies only to the
  requester, and becomes passive again. Its API is a set of message sends
  and replies, not methods. **Lemma (to state and prove):** such an
  agent behaves as an object with a sequential specification whose
  operations are atomic, taking effect when the request is handled. The
  lemma lets an application be reasoned about as state and operations
  rather than message histories.
- **An LLM agent** is a sequential agent whose steps are chosen by a
  role (an LLM, stateless) and carried out by its Python part. Calling
  the LLM changes only local state.
- **Termination** is the classic condition: every agent passive and no
  message in transit (the runtime's quiescence: sent equals received
  everywhere). When an application's agents stop initiating is the
  application's own algorithm (one judge decides; or every agent must
  write something; or a bound is reached). A stopped agent is never
  restarted, so "every agent has stopped" is stable. See
  `docs/internals/design/passive_whiteboard_design.md`.
- **Acting on the world** is a message to a sink, which is an agent like
  any other; so external effects appear in every analysis of who can
  reach what.

Consequences to keep in view:
- A read is two messages, so its answer may be stale on arrival.
- A write with no reply takes effect some time after it is sent. Writes
  to one object take effect in the order sent (one FIFO path); across two
  objects nothing orders them. Atomicity across objects needs
  acknowledged writes. Which applications need it is open.
- The sender of a request must be known from the wiring, not from a
  field the sender writes, or no access rule can be enforced.
- **Open (Mani, later): can an operation wait?** For a whiteboard,
  waiting for a change of state, such as a read answered only when the
  board has changed since version v, instead of polling with an alarm.

## The settings: where guardrails go

Each is a dial an experiment can turn.

### 1. Object types (structural guardrails)

An office has queues, routers and coordinators. The research allows
other types, each a small reactive agent in Python. Each type is a
guardrail that constrains what can happen without checking what is said:

| Type | Operations | What it rules out |
|---|---|---|
| append-only list (whiteboard) | read, append | erasing or rewriting the record |
| slots, one per agent | read all, write own | an agent damaging others' entries |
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
agents and what they do.** Built without changing the runtime: the table
is a directory agent whose rows come from what roles already declare
(name, `emits:`, `in:`, `out:`; the contract is the advertised
interface). A dynamic send is a message to a switchboard agent,
`{"to": "Quinn", ...}`, forwarded only if the policy allows that sender
to reach that receiver. The policy is the guardrail: allow all; only
listed pairs; only receivers whose `in:` accepts the message. Who can
influence whom is reachability over the policy, computable before the
run (as `dsl check` computes reachability now).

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

Python limits on each agent: writes (`max_notes`), reads
(`max_reads`), cost, time. They make every run end however the LLMs
behave; progress theorems then read "the goal is reached, or an agent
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
may run, in an agent of its choosing. Since stopped agents make "all
stopped" stable, the paper may not need it.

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
3. On a branch, after 2.1.0: object types, the directory and
   switchboard, relation checks; then the experiments.

Unproven claims stay out of the course's homework until proved.
