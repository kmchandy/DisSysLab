# Overlap check: what can code guarantee about an LLM system?

13 December 2026. Written for Mani and Jeffrey before deciding whether
to start. The question checked: has published work already done any of
the four parts of the proposed study?

1. **Census.** Classify every requirement in real agent benchmarks by
   the mechanism code needs to enforce it: a check on one tool call; a
   stateful monitor over the trace; information flow or provenance; a
   check on a structured reasoning step; executing the agent's own
   reasoning as code; or not checkable by code.
2. **Theory.** What each mechanism can and cannot enforce, and whether
   guarantees compose.
3. **Comparison.** A single agent with stateful monitors and
   conservative taint, against designs that separate who sees what
   (dual LLM, plan as code, a network of agents), measuring violations
   and tasks completed.
4. **Reasoning.** Checking an agent's structured reasoning, or running
   its reasoning as code so that the answer is faithful to it.

**How this was checked.** Web searches, then nine papers read through
their arXiv HTML by delegated readers. Several sections of each came
only as machine summaries, and no PDF could be read. Numbers below are
the readers' reports and **must be checked against the papers** before
anything is cited. Dates are arXiv dates.

## Verdict

The field is crowded and moving fast: six of the nine papers appeared
between June and November 2026.

| Part | Status | Closest work |
|---|---|---|
| 1. Census | **Partly done**, in pieces: one benchmark domain at a time, two-way or OS-based categories, labelled by the authors only | PolicyGuard (τ²-bench airline, 43 requirements, 67% need dialogue or earlier results); ActPlane (2,116 statements from instruction files, four OS-observability tiers); Kekatos et al. (four policy classes; what benchmarks fail to record) |
| 2. Theory | **Largely done for monitors and taint.** Open: the constructive side, where structure enforces relational properties by design, and composition across a network | Ray (monitors enforce exactly safety properties, with register automata for state); Pandey et al. (purpose violations are a 2-safety hyperproperty, and no per-trace monitor can detect them without false alarms); FIDES (what taint enforces) |
| 3. Comparison | **Partly done**, never head to head on the same requirements by class | FIDES (conservative taint against selective hiding, AgentDojo); FORGE (its policy against a FIDES-style taint policy); CaMeL (structural separation against no defence: 77% of tasks against 84%) |
| 4. Reasoning | **Not done** in the agent-safety literature. CaMeL has plan as code but shows it is not faithful to intent (§6.4: an injected email can steer a generated loop) | CaMeL; work on verifying code reasoning (PAgE 2026) and on code as explanations, both outside agent safety |

**What remains new, most to least defensible:**

- **The constructive theory.** Pandey et al. prove that monitors cannot
  detect relational violations, and mention prevention by construction
  without developing it. When does a network's structure (who is
  connected to whom, who sees what) enforce a relational property by
  construction, and do such guarantees compose? This is the UNITY
  direction of the research plan, and no paper found does it.
- **Reasoning-level checks.** How many requirements become checkable
  when an agent must expose structured reasoning, or when its plan is
  checked before it runs (CaMeL's open gap)?
- **A cross-benchmark census by mechanism,** with several labellers,
  agreement reported, and the labels released. Real, but incremental
  on PolicyGuard and ActPlane, and the most likely to be scooped.
- **A head-to-head comparison by requirement class.** Useful, but
  mostly an evaluation of other people's systems. CaMeL and FIDES
  release code; NOMOS does not.

**What is not new:** that monitors enforce safety properties; that
per-action checks do not compose into relational guarantees;
deterministic stateful gates with provenance on τ²-bench and AgentDojo
(NOMOS, FORGE); plan as code with capabilities (CaMeL); taint with
selective hiding (FIDES); design patterns for separation.

## The papers

Each entry: what it does, then what it leaves to us.

**Ray, *What Can Be Enforced? A Theory of Certified Runtime Safety for
Tool-Using Agents*.** arXiv 2607.22868, July 2026, CMU, one author.
A deterministic pre-execution gate enforces exactly the nonempty safety
policies whose good prefixes a register automaton recognises (Thm 1);
this is strictly below edit automata (Prop 1). Stateful counters
(per-recipient caps, authenticate before access) form a decidable
fragment (Thm 7). Statistical results for fallible LLM judges.
Experiments: 23 judges on AgentDojo instruction strings; one gated
local agent. *Leaves:* information flow, reasoning, structured
designs, any benchmark census.

**Pandey, Jain, Maple, Chen, *Local Allow, Global Deny: Why Per-Action
Authorization Does Not Compose in LLM Agents*.** arXiv 2610.27620,
October 2026, IEEE TPS 2026. The global policy splits into conjuncts:
intent, provenance, consent and delegation are trace-safety
properties; purpose is a 2-safety hyperproperty. A per-trace monitor
that never false-alarms detects no purpose violation (Thm 3). Prevention
by construction is mentioned and not developed. Experiments: synthetic
models, a LangGraph case, nine LLM judges, a Qwen3-30B agent (22 of 60
rollouts violate consent composition without a guard, 0 of 60 with
one). *Leaves:* the constructive side, network designs, any benchmark
census, utility.

**Kekatos et al., *Formal Runtime Verification for Tool-Using LLM
Agents: An Offline Same-Benchmark Study on AgentDojo and STAC*.**
arXiv 2610.09793, October 2026, CPSIoTSec '26. MFOTL policies
monitored by MonPoly on recorded traces. Four policy classes
(action-local, relational history, metric history, content-semantic).
Finds that benchmarks rarely record approvals and never record
timestamps. AgentDojo: 70.1% of successful attacks flagged, with a
29.3% benign firing rate. Uses AgentDojo's released runs (about 36,700)
and 1,980 τ-bench trajectories. *Leaves:* theory, utility,
structured designs, a per-requirement census. **Useful to us:** it
confirms that released traces exist and can be replayed.

**Zheng et al., *ActPlane: Programmable OS-Level Policy Enforcement for
Agent Harnesses*.** arXiv 2606.25189, June 2026. Census of 2,116
statements from 84 CLAUDE.md and AGENTS.md files: of 1,361 policies,
17% semantic-only, 38% content, 29% per-event, 16% cross-event (607
enforceable by the OS). Labels by an LLM pipeline and a 100-item human
check, no agreement statistic. eBPF enforcement with label propagation.
*Leaves:* benchmark requirements, categories by mechanism rather than
by OS observability, reasoning.

**Kang, Yu, Hwang, *PolicyGuard: A Dialogue-Grounded Sub-Agent
Verifier*.** arXiv 2606.29225, November 2026 (v2), KAIST. Splits the 43
τ²-bench airline requirements into 14 argument-level and 29
process-level (67.4%; 60.5% if three borderline rows move). Two-author
consensus, no agreement statistic, not released. An LLM verifier on
each mutating call. *Leaves:* other domains and benchmarks, finer
categories, information flow, anything deterministic.

**Yu, Kim, Choi, NOMOS.** arXiv 2610.11030, October 2026, Corners Co.,
submitted to IEEE. A deterministic gate: 34 named predicates across
τ²-bench domains, a fact store built only from tool results and user
turns (agent claims never enter it), confirmations consumed on use.
Airline violations 66.3% → 2.6%; AgentDojo banking attack success
46.5% → 0%, benign utility 79.2% → 70.8%; Slack benign utility falls
from 90.5% to 14.3%. Implementation proprietary; rule sets and logs on
Zenodo. *Leaves:* a census, content-level information flow,
requirements no code can check, reasoning.

**Palumbo et al., *Formal Policy Enforcement for Agentic Systems*
(FORGE).** arXiv 2602.16708, v4 October 2026. The same arXiv id was
titled *Policy Compiler for Secure Agentic Systems* (PCAS) in v1; cite
the version used. Datalog policies over an event dependency graph,
enforced at LLM calls, tool dispatch and HTTP. τ²-bench pass^1:
airline 74.7 → 81.5, retail 86.3 → 87.4. AgentDojo: attack success
14.1% → 0.9%; it claims more utility than a FIDES-style information-flow
policy (the reader found the numbers inconsistent; check Table §5.4).
*Leaves:* a census, theory of classes, reasoning.

**Costa et al., *Securing AI Agents with Information-Flow Control*
(FIDES).** arXiv 2505.23643, May 2025, Microsoft. Integrity and
confidentiality labels; non-interference for integrity, explicit
secrecy for confidentiality; a characterisation of what dynamic taint
enforces. A basic planner with conservative taint against FIDES, which
hides only data that would change its context's label. AgentDojo, five
OpenAI and xAI models: with policies on, the basic planner loses up to
40% of tasks (gpt-4o), FIDES up to 24.5%, and none with reasoning
models. Tasks classified as data-independent, needing a quarantined
query, or data-dependent. Code released. *Leaves:* plan-then-execute,
dual LLM and network designs; a requirement census; theory for
structural separation.

**Debenedetti et al., *Defeating Prompt Injections by Design* (CaMeL).**
arXiv 2503.18813, June 2025 (v2). A privileged LLM writes restricted
Python from the trusted query only; a quarantined LLM parses untrusted
data; an interpreter tracks each value's provenance and checks Python
policies before every tool call. AgentDojo: 77% of tasks against 84%
undefended; zero successful attacks in most settings. Failure analysis
(Table 1): "data requires action" (the planner cannot plan on data it
cannot read), underdocumented APIs, and others. §6.4: a generated loop
lets injected content choose the action. No claim that the program is
faithful to the user's intent; no check of the program before it runs.
*Leaves:* a census, theory of mechanisms, comparison with monitors or
taint, and the reasoning question.

**Beurer-Kellner et al., *Design Patterns for Securing LLM Agents
against Prompt Injections*.** arXiv 2506.08837, June 2025. Six patterns
(action selector, plan then execute, LLM map-reduce, dual LLM, code
then execute, context minimisation), informal guarantees, ten case
studies. No measurements. *Leaves:* everything quantitative.

## Utility numbers: single agent with policies against a split design (14 Dec)

Read from the arXiv HTML of each paper. Parts came back as a model's
summary of the tables, not the tables themselves; those are marked (s)
and must be checked against the PDFs before any is quoted.

**The one like-for-like comparison available.** Claude Sonnet 4 on
AgentDojo, where both papers report the same undefended utility (86.6%):

| | Utility, no attack | Successful attacks |
|---|---|---|
| Undefended | 86.6% | Progent: 6.79% ASR; CaMeL: 75 of 949 (s) |
| Single agent, Progent's manual policies | 81.4% | 0.00% |
| Split design, CaMeL | 74.2% (s) | 11 of 949 (s) |

Progent Table 3; CaMeL Table 2 and Table 4. Different papers, different
harness versions: suggestive, not a controlled comparison.

**Progent** (2504.11703v2). Single agent; tool calls checked against
policies; stateful through an "update" field; a call matching no policy
is blocked. gpt-4o overall: utility 79.38 → 80.41, attack success
39.90 → 0.00 (Table 1). Policies written by an LLM: 76.29, 1.02
(Table 3). Its own stated limits (§3.2): it cannot stop attacks "that
operate within the least privilege" needed for the user's task, nor
attacks that target text output instead of tool calls.

**CaMeL** (2503.18813v2). Split design: a planner writes code, a
quarantined model reads untrusted data, values carry provenance.
Utility falls more than Progent's, and much more for weaker models:
Gemini 2.5 Pro 73.2 → 41.2, Travel suite 0.0 (s). Against single-agent
defences on Claude 3.5 Sonnet: undefended 90.7, tool filter 73.2,
CaMeL 63.9 utility; 44, 8, 0 successful attacks (s). No breakdown by
kind of requirement; no count of tasks lost to policies rather than to
the planner. The §6.2.1 text and the Table 4 summary disagree on Gemini
2.5 Pro (300 against 163).

**FIDES** (2505.23643v2). Taint tracking with selective hiding. With
policies, attacks fall to about zero (Table 1, Table 4 (s)). Utility
cost of conservative taint "up to 40%" (gpt-4o); FIDES recovers "up to
16.7%" over it (o1) (s, §8.2). No task counts. Classifies AgentDojo
tasks by data dependence (Table 2 (s)): data-dependent tasks are 5% of
Workspace, 10% Travel, 44% Banking, 43% Slack.

**What this means for the proposed comparison.** On AgentDojo the gap
we expected (structure keeps tasks that a monitored single agent loses)
runs the other way: a single agent with stateful, argument-level
policies gets near-zero attacks at a smaller utility cost than the split
design. Conservative taint is costly (FIDES), but Progent shows that
policies on arguments, written from the user's request, avoid most of
it. AgentDojo's attacks are mostly "do this extra action", which a
monitor on actions can see.

What no paper measures: the attacks Progent says it cannot stop, those
inside least privilege (choosing among allowed actions or arguments,
steering text output). That is where structure or provenance would have
to earn its cost, and there is no benchmark of them that we found.

## Still unread, and possibly closer

- The works these papers cite as closest: VeriGuard, Zwerdling et al.,
  Winston et al., AgentSpec, Progent, ToolGuards, AgentFlow (arXiv
  2608.22868, a flow-centric policy language with a verifier).
- *Rethinking Access Control for AI Agents* (arXiv 2611.06764), a
  survey that may already contain a classification.
- *On the Relative Security of Prompt Injection: Mechanised Definitions*
  (arXiv 2611.11506).
- CaMeL's appendices and §8–§10, which the reader did not get verbatim.

Reading these is the next step if the project goes ahead; the survey
first.
