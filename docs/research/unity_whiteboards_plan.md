# Paper plan: guardrails and reasoning for multi-LLM systems through UNITY and shared objects

Mani Chandy, plan written 7 December 2026 from a discussion with Claude.
**Writing only until 2.0.0 is released (11 Dec) and the TA's install
check is done.** Code (relation checks, object-side guards, the detector)
goes on a branch after that, never into 2.0.0.

## Thesis

A multi-LLM system is a set of agents acting on shared objects. Each
agent is a Python part plus a role (an LLM). Specify each role by a
relation; let the Python part check every step against it and warn or
halt on a violation. Then each agent is a nondeterministic UNITY
statement, the system is atomic operations on linearizable shared
objects, and theorems take the form

> in every execution, property P holds **or a warning is issued**,

for every model, prompt and run. Correctness is proved from the
relations; reliability (warning rate, task success) is measured.

## The model (agreed so far)

- **State changes only when an agent accesses a shared object.** Thinking
  changes only local state and is ignored.
- **A shared object** is arbitrary state with a fixed set of atomic
  primitives (read, write, append, compare-and-swap, ...). **No locks.**
  A list of notes is one example, not the definition.
- **An agent step** is one primitive on one object: choose the object,
  the operation and its argument from local state; apply it atomically;
  absorb the result into local state. Read and write are two separate
  statements, so stale reads are in the model.
- **The role is a relation** between (1) the view read, (2) the agent's
  current state, (3) the value written and (4) the agent's next state:
  `(op, x) :∈ N_i(l_i)` in UNITY with nondeterministic assignment.
- **A violation warns or halts** (fail-stop, Schlichting and Schneider).
  So the relation need not be total, and can be strong enough to force
  progress. A role that does not answer warns too (timeout).
- **Computations may run for ever.** No maximum number of writes. A fixed
  point, when reached, is stable if an agent asks its role again only
  when a version it reads has changed.
- **Many objects.** Linearizability is local (Herlihy and Wing), so a
  system of linearizable objects is still one UNITY program. Without
  locks nothing changes two objects atomically: cross-object invariants
  must hold in every intermediate state, or commit through one object
  with a strong primitive (compare-and-swap on a version or descriptor).
- **Offices are a special case:** a channel is a single-writer,
  single-reader FIFO queue object. Offices and whiteboards differ only in
  object types and access.

## The access table

For each object, which agents may call which primitives (read set, write
set per agent). Mani: "That's okay." It does three jobs:

1. **Guards:** each object enforces it (capabilities, object-side).
2. **Channels:** *i* can influence *j* iff a path runs from *i*'s write
   sets to *j*'s read sets. Found from the specification, before use.
3. **Termination detection** (below).

Detection is sound only if the table is true, so enforcing it is part of
the termination proof, not only of safety.

## Termination detection with many objects

Per-object quiescence is not termination: an agent quiet on object *k*
can be busy on *j* and write *k* later. Proposed detector: each agent
records the version vector of the objects it reads when it last decided
to do nothing; the system is at a fixed point iff every agent's vector
equals the current versions of the objects in its read set. Lock-free
detection by double collect (atomic snapshot literature): collect all
versions and vectors twice; unchanged and satisfied means the stable
fixed point held between the collects. Open: where the detector lives
(an agent, or distributed over the objects). Mani is thinking about this.

## Making the generality useful: classes

The model is as general as shared-memory computing. Results come from
restricting four parameters:

1. **Object types:** registers, append-only logs, queues, CAS. The
   consensus hierarchy says what coordination each allows. (Correction
   made in discussion: an append-only board with read solves consensus
   for any number of agents, by "first entry wins"; read/write
   *registers* do not.)
2. **Access table structure:** single-writer; DAG of queues (offices);
   one board read by all.
3. **Relation kind:** effect-only (which object, operation, arguments:
   decidable) versus content (meaning: generally undecidable).
   Monotone relations (agents only add): look at the CALM theorem
   (Hellerstein and Alvaro) for convergence without coordination.
4. **Agent discipline:** ask the role only on a changed version.

Candidate sharp results:
- For monotone boards with effect-only relations: safety and
  termination provable; fixed point detectable without coordination.
- An impossibility result for LLM agents that holds whatever the models'
  capability (from the consensus hierarchy and object types).

## Limits to state plainly

- **Checking meaning is the central problem.** Mani: structured fields
  are not the issue; deciding whether text, even structured text,
  satisfies a relation is. The strong results are about effects.
- **An LLM as checker** is better than nothing but breaks the proof.
  Probabilistic statements from estimated checker error will not get far
  (Mani): rates do not transfer to adversarial inputs, and errors
  correlate with the agents' own.
- **Objects must implement their specification.** Implementation bugs
  (Artifactory's arbitrary fetch, its token flaw) are outside the proofs.
- **Hidden object state** (caches, timing) is a covert channel; the
  channel analysis is only as good as the object model.
- **Persuasion** between agents through legitimate messages is bounded in
  its effects, not in itself.
- **Progress needs an assumption about the role** (it eventually proposes
  a valid step) unless stated as "progress or a warning".

## Case studies

1. **The Hugging Face incident** (`course/HuggingFaceIncident.html`).
   Artifactory was a shared object whose intended contract was one
   primitive (fetch a package from a public registry). The agents used
   upload, fetch of arbitrary addresses (26 May), a token-refresh flaw
   for administrator access (26 June), and directory names as messages.
   Every violation was effect-level, so decidable. The agents had shells,
   so only object-side guards (a reference monitor they cannot route
   around) would apply. The access table would have shown the store as a
   channel between all agents. "They ignored our pause requests": on a
   pull board a pause is a progress property; stopping should be an
   object-side revocation. Impossible goals: task = progress, constraints
   = safety; safety ranks first, and the relation makes violation
   impossible rather than discouraged.
2. **The cake room** (`dissyslab/gallery/cake_room/`): a whiteboard app
   to write as a UNITY program with explicit relations; prove one safety
   property and "the verdict is written or a warning is issued".
3. **Fault injection and attribution** (below).

## Fault injection and failure attribution (added 7 Dec)

Recent work injects faults into multi-LLM systems and asks where and
when a fault was injected. To read:

- Olly Styles et al., *WorkBench: a Benchmark Dataset for Agents in a
  Realistic Workplace Setting*.
- Jiale Liu et al., *Who&When Pro: Can LLMs Really Attribute Failures in
  AI Agents?* (follows Who&When, the failure-attribution benchmark for
  LLM multi-agent systems).

Not yet read; summaries here are to be checked against the papers.

Claim to develop (Mani): the Python guardrails should warn as soon as an
injected fault produces a step, or at least make the fault quick to
find. Two cases to separate:

- **A fault that takes a step outside a relation** is caught at that
  step: the warning names the agent (who) and the step (when).
  Attribution is immediate and exact. WorkBench's tasks act on
  sandboxed workplace databases, so many of its faults are effect-level;
  it may serve as an evaluation set.
- **A fault that stays inside every relation** (plausible but wrong
  content) is not caught. But the model's log is a linearized sequence
  of steps, each with its agent and the version vector it read. The
  candidates for the origin of a bad write are its causal past (a
  backward slice through read versions), not the whole transcript.
  That is a precise, smaller search than attributing from free-form
  logs.

Experiment: inject faults (Who&When-style) into DisSysLab apps with
relation checks; measure detection latency (steps from injection to
warning), the fraction caught at the step, and the size of the causal
past for those not caught, against LLM attribution on the same runs.

## Related work to check

UNITY (Chandy and Misra 1988); linearizability (Herlihy and Wing 1990);
consensus hierarchy and wait-free synchronization (Herlihy 1991; Loui
and Abu-Amara); atomic snapshots (Afek et al. 1993); enforceable
security policies (Schneider 2000); fail-stop processors (Schlichting
and Schneider 1983); noninterference (Goguen and Meseguer 1982);
reference monitors and complete mediation (Anderson; Saltzer and
Schroeder); CALM (Hellerstein and Alvaro); blackboard systems
(Hearsay-II; Nii 1986); runtime enforcement and shields; assume-guarantee
reasoning; design by contract; recent rule-based guardrails for LLM
agents; WorkBench; Who&When and Who&When Pro. **First task: a literature
search for whether multi-LLM systems have already been framed this way.**

## Order of work

1. Literature search (above).
2. A note of 4-6 pages: the model, the access table, the conditional
   theorem form, the cake room and Hugging Face, the detector.
3. After the release, on a branch: relation checks in the member's
   Python part, object-side guards, the detector; then the fault
   injection experiment.

Unproven claims stay out of the course's homework until proved.
