# Harbor: what it supplies and what this project would add

Inspected repository: `harbor-framework/harbor`, commit **17d91f43ffad95d265ed0e32a35d93bc85083516**. Its `pyproject.toml` says 0.23.0, but this is a main-branch snapshot, not evidence every inspected feature exists in the published 0.23.0 package. Source references below are pinned. Harbor code was not modified. A later offline check executed its actual Pydantic schemas and `JobPlan.from_resolved`, without starting any job, trial, agent, or environment. On **11 October 2026**, a separate offline selection prototype was implemented and tested; its scope and limitations appear below. An attempted current upstream HEAD check failed DNS resolution, so the source-level findings remain pinned rather than claims about current main.

## The basic execution model

**Public registry follow-up, 12 October 2026:** a separate read-only inspection
of all twelve Hub inventory pages found 349 public packages. DeepSWE 1.1
(113 tasks), Terminal-Bench 4.0 (66), SWE-Marathon v1.1 (20), and a ProgramBench
port (200) are present. Harbor's Finance Agent 50-task package, Harvey LAB
1,251-task package, and OSWorld-Verified 361-task package do not establish
support for Finance Agent v2, LAB-AA1.1 or OSWorld2.1 from Meta's Wonder release.
Package semantic versions and benchmark tags also differ: TB4 is tagged
`4.0.0` on package revision 4/version 3.0.1. Pin the digest/tag explicitly.
[Registry pages, revisions and hashes](../sources/muse-harbor-inventory-2026-10-12.json)
and [benchmark/outcome inventory](evaluation-data-sources.md) document this
inspection. It does not update the pinned source-level executor validation above.

A task packages an instruction, configuration, environment definition, and verifier; it may include an oracle solution. A trial executes one agent on one task. A job organizes many trials, including configured repetitions. The agent is the complete implementation/scaffold, not just a model name. The verifier turns artifacts or environment state into a reward. ATIF standardizes a representation of the agent's trajectory. [Task documentation](https://docs.harborframework.com/tasks/overview), [ATIF documentation](https://docs.harborframework.com/agents/atif).

This is valuable for the proposed research because it connects statistical results to executable task definitions, final verifier outcomes, trace provenance, and costs. Harbor does not by itself guarantee that a task bank represents a deployment population, that stochastic runs are independent, or that a partially observed trajectory can be scored as though it had completed.

## Source-level extension map

| Component | Verified behavior | Consequence |
|---|---|---|
| [`JobPlan.from_resolved` / `build_trial_configs`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/job_plan.py#L23) | Separates resolved tasks, trial expansion, task downloads, lock construction, and aggregation | A selection manifest can be attached before dispatch without replacing the concurrency queue. |
| [`TaskLock` / `TrialLock`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/models/job/lock.py#L72) | Task content digest plus agent/environment/verifier and timeout settings have existing representations | Build statistical identity from these resolved records, not task name alone. Harness version and attempt identity also belong in the selection contract. |
| [`TrialQueue`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/trial/queue.py#L244) | `submit` returns a coroutine; caller chooses scheduling; queue handles concurrency and retries | An external controller can submit incremental batches. API stability still needs confirmation. |
| [`Job._run_trials_with_queue`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/job.py#L1144) | Submits the remaining configured trials and creates tasks for all of them | Default job execution is not an adaptive task-selection loop. |
| [`TrialEvent`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/trial/hooks.py#L17) | Start, environment start, agent start/end, verification start, end, cancel | Lifecycle events do not constitute a universal per-action observation API. |
| [`BaseJobPlugin`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/models/job/plugin.py#L18) | Job start/end extension points; plugins can register hooks | Suitable for reporting and lifecycle metadata. A generic online stop policy needs more. |
| [`Trial.add_log_callback`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/trial/trial.py#L446) | Structured stdout/stderr chunks with trial and phase metadata | Log chunks are not necessarily semantic completed agent steps. |
| [`sync_trajectory`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/trial/sync_trajectory.py#L111) | For supported streaming environments and installed agents, polls native session logs and converts ATIF | Live prefixes are possible in a subset of configurations; polling can be stale or incomplete. |
| [`BaseMetric` / reward aggregation](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/metrics/base.py) | Metric interface receives rewards; common aggregation maps missing rewards to zero | Deliberately censored runs cannot enter an ordinary mean as missing/zero without changing the target. |

The source tree has evolved beyond some descriptions in `AGENTS.md`; the actual scheduler at this pin is `TrialQueue`, not an assumed `orchestrators/` implementation. Search the checked-out code before designing against an older architectural description.

## Selection prototype, 11 October 2026

The **9 October FAQ-first scope** supersedes the prefix-stopping stages below
as the immediate contribution. A concrete offline
[plan/observe/report prototype](../../experiments/harbor-selection-prototype/README.md)
now exercises that contract with 22 passing tests (16 selection/statistics,
six pinned JSON-adapter tests). It is a reviewable precursor,
not a full FAQ implementation or a Harbor feature. No live agent, cloud job,
maintainer message, or public PR was launched. Source pins and hashes are in
[the inspection manifest](../sources/harbor-selection-2026-10-11.json).

The manifest declares a finite bank of task-attempt units, task content digests,
an evaluation-protocol record, historical predictor provenance, fixed
predictions, and optional prior costs. Target labels are held in a separate
file. `plan` freezes every draw before dispatch, logs the selected probability,
prediction, whole-bank prediction mean, seed, and uniform random draw, and hashes
the manifest and predictor state. `dispatch` emits unique selected units and
their associated draw indices in groups; it is explicitly not a launchable
Harbor config. `observe` stores one normalized outcome per selected unit with
exclusive creation. `report` refuses protocol/revision mismatches, conflicting
duplicates, and rewards attached to error statuses.

The [pinned JSON adapter](../../experiments/harbor-selection-prototype/ADAPTER.md)
now maps an exported resolved `JobPlan`/`JobLock` and historical predictions into
this manifest, then checks `TrialResult` plus its per-trial `lock.json` before
extracting the declared reward and model cost. Synthetic public-schema fixtures
exercise the complete CLI flow. The current `protocol` object remains a producer
assertion, not proof that an executor actually used those settings. A follow-up
[actual-source runtime check](../../experiments/harbor-selection-prototype/ADAPTER.md#actual-runtime-follow-up)
passed Pydantic validation/full-serialization roundtrips and built two native
`JobPlan` trials from local task files. No dependency was installed and no trial
was executed. The native export correctly fails the adapter's commit guard:
loading pinned source with the installed 0.24.0 dependency runtime leaves
`JobLock.harbor.git_commit_hash` null because Harbor reads distribution metadata.
The unmodified rejection is saved alongside the successful schema/planning
checks. Loaded-source versus installed-distribution provenance needs an explicit
policy before live integration; live-executor compatibility remains unverified.
Keep secrets out of this record; do not copy agent environment variables or `.env`.
The historical exclusion declaration is likewise auditable metadata, not a
mechanical guarantee that the predictor avoided target labels.

Two inspected details matter for the upstream patch: `TrialResult.task_checksum`
uses deprecated `dirhash`, whereas `TrialLock.task.digest` uses the packager's
content hash, so they must not be equated. Also, per-trial lock persistence uses
`exclude_none=True`; the adapter normalizes null-valued object fields when
matching lock hashes, while retaining full configuration hashes. It deliberately
rejects automatic retries, unsupported multi-step/regrade modes, unpinned task
refs, and literal credential/environment values. Missing costs remain missing.

### What batching does and does not change

For fixed predictions p and strictly positive q, the implemented estimator is

\[
\widehat\theta=\frac1N\sum_{j=1}^N p_j+
\frac1B\sum_{t=1}^B\frac{y_{I_t}-p_{I_t}}{Nq_{I_t}},
\qquad I_t\overset{\mathrm{iid}}\sim q.
\]

Conditional on a fixed bounded label bank, it is exactly unbiased at a fixed
draw budget B. This is the frozen special case of FAQ's correction, not FAQ's
complete policy. Proposals are uniform, a uniform mixture with
sqrt(p(1-p)), or the separately labeled heuristic sqrt(p(1-p)/prior_cost).
The published implementation additionally fits factors, updates the new-model
posterior, and combines uncertainty and active information scores. Those
operations are absent here; supplied predictions could come from FAQ later.

All draws can be assigned beforehand and the unique executions can use Harbor's
shared queue. Dispatch-group size and completion order have no effect on the
estimate. There is no statistical reason for this frozen design to wait for one
group to finish before filling a free slot. A future adaptive version must
freeze each next batch's predictions and probabilities using only information
available before its assignments, then retain each draw's original correction.
Recomputing earlier corrections with a later fitted predictor generally breaks
the conditional-mean argument. The present Hoeffding proof is for the wholly
frozen design; it does not automatically transfer to adaptive proposals or to
stopping when a displayed interval is narrow enough.

The finite-budget bound uses

\[
a=\min_j\frac{-p_j}{Nq_j},\quad
b=\max_j\frac{1-p_j}{Nq_j},\quad
r=(b-a)\sqrt{\frac{\log(2/\alpha)}{2B}}.
\]

Then [theta_hat-r, theta_hat+r] has coverage at least 1-alpha under the declared
fixed-bank design. It can be extremely wide. The report intersects it with
[0,1] and also offers intersection with deterministic bank bounds
[sum(observed y)/N, (sum(observed y)+N-k)/N]. The sample standard deviation of
draw corrections divided by sqrt(B) is only a diagnostic; a normal interval
can badly under-cover with rare residual errors. A finished draw budget is
required: retaining fast completions while dropping long/error trials introduces
outcome-dependent missingness. Missing selected outcomes produce no corrected
estimate here, while deterministic bank bounds remain valid.

### Duplicate and cost semantics

Draws are with replacement, but repeated selections of the **same task-attempt
unit** reuse its fixed label and incur one execution cost. Those repeated draws
still appear in the importance average. A fresh stochastic retry is a different
unit, and retrying until success would change the outcome. The prototype does
not estimate mean success over future agent reruns, quantify run-to-run
uncertainty, or validate that agent outcomes are unaffected by concurrency.
These distinctions must be settled before a live benchmark claim. Skyler's
existing without-replacement work is the relevant next design, not new novelty.

For cached fixed units, expected executions are sum_j[1-(1-q_j)^B] and a prior
cost projection is sum_j c_j[1-(1-q_j)^B]. The cost heuristic above is motivated
by a different, fresh-query expected-cost objective; it is **not** proved optimal
for this nonlinear cached objective. Token/model costs are not wall-clock time:
a shared queue also depends on parallelism, startup, and stragglers. Fixed B
does not enforce a hard USD limit. A budget interruption must remain distinct
from a graded zero; optional-budget stopping requires a separately valid design.

The six-unit [synthetic fixture](../../experiments/harbor-selection-prototype/results/synthetic-demo-2026-10-11/report-v2.json)
uses 12 draws and selects every unit. The correction is 0.6492 despite the exact
observed census mean of 0.5; its standalone robust interval is [0,1]. The
combined interval is [0.5,0.5]. This is useful negative evidence about treating
draw count as saved executions. It is not a performance comparison or a reason
to use the noisy correction once the full census is available.

### A small upstream contribution that can be reviewed

The narrow seam is **after task/agent/attempt resolution and before queue
submission**, with a persisted sidecar linking a full target-bank identity to a
selected set of exact trial configurations. Existing `JobPlan` and `TrialLock`
avoid inventing a new scheduler or a generic plugin framework. In particular,
passing a sampled task list through ordinary `n_attempts` expansion can silently
change multiplicities: `build_trial_configs` forms attempts × tasks × agents.
The sampling unit and attempt-to-trial mapping must be explicit before expansion
or selection must operate on the already expanded units.

A review sequence:

1. Human-authored concise RFC, using this prototype as supporting evidence:
   fixed-bank/task-attempt target, exactly one agent/protocol initially, explicit
   externally fitted predictions, frozen batches, and separate weighted report.
   No trajectory stopping or broad method-registration interface in this change.
2. Implement an opt-in resolved-plan selector and sidecar persistence. Bind unit
   IDs to selected `TrialConfig`/`TrialLock` identities; add deterministic resume
   validation that refuses changed bank, protocol, predictor, or selected draws.
   Keep a complete target-bank digest even though only a subset is executed.
3. Use the current queue for resource-safe execution and the standard verifier
   for raw rewards. Import selected outcomes into the separate estimator report.
   The default `Mean` of selected rewards must not masquerade as the estimated
   full-bank score; keep both meanings explicitly labeled in JSON/UI.
4. Offline tests in upstream unit-test conventions, plus a tiny
   no-model oracle/mock executor integration to verify lock mapping,
   resume, retry identity, and completion order. No paid smoke test is needed for
   selector mathematics. Review the statistic independently before exposing
   confidence intervals as a production guarantee.

The October 11 [FAQ adaptation](../../experiments/batched-faq-replay/README.md)
now fits historical factors and compares frozen, sequential, and batched designs
on a public fixed-outcome bank. Its small-history sensitivity and interval
failures argue for retaining simple corrected uniform sampling as a baseline;
live stochastic-attempt and equal-cost comparisons are still outstanding.
The first useful PR can expose
the frozen planning seam without claiming every FAQ component or real savings.
Harbor's contributing policy asks for design discussion before interface/core
changes and human first/last drafts of public prose; no acceptance is assumed.

## Trace semantics that matter statistically

The inspected docs describe ATIF 1.7 and older compatible versions. Steps contain agent/tool/environment content and optional timing/metrics. Token counts, logprobs, cost, and timestamps are not universally present. The `llm_call_count` may be absent, zero, one, or more than one. Therefore an ATIF step is not automatically one model call, one unit of cost, or one statistical observation. [ATIF schema](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/docs-mintlify/agents/atif.mdx).

An importer should distinguish copied context from new actions; detect subagent traces; avoid adding subagent costs twice when a root aggregate already includes them; and remember that cached prompt tokens are a subset of prompt tokens in the schema. Missing metrics must remain missing, not silently become zeros. Preserve raw-to-normalized provenance and parser version.

Live ATIF syncing is a preview path. The eventual post-run conversion is authoritative, and the background sync only applies under its documented conditions. A controller needs an explicit notion of the latest fully observed checkpoint, observation timestamp, and accumulated cost. Filesystem polling alone does not guarantee an action-boundary stop.

## Resume is not complete environment checkpointing

[Trajectory loading](https://docs.harborframework.com/jobs/loading-trajectories) supports portable ATIF or supported native agent sessions. Native sessions can preserve agent-specific conversational state more faithfully; ATIF conversion can lose agent-specific details. Neither implies that the working filesystem, running processes, external services, credentials, or tool state have been restored.

For randomized continuation, the simplest design makes a decision while the run is alive: continue unchanged or terminate it. It does not require a restart. The statistical target still requires checking that monitoring and decision latency do not materially alter the kept runs' budget or behavior.

For intervention/branching studies, restoring a transcript alone is inadequate. A snapshot contract must list exactly which state is preserved and what is outside the reproducible boundary. Begin with container-local tasks and a supported agent, and validate an unchanged control branch before interpreting any treatment effect.

## Multi-step tasks and intermediate verification

Harbor has [multi-step tasks](https://docs.harborframework.com/tasks/multi-step): state persists in an environment across explicit task steps with their own instructions and verifiers. Conversation resumption is separately configurable. Threshold rules can change whether subsequent steps run.

Converting a free-form task into a sequence of prompted, verified subtasks changes the agent protocol. Giving verifier feedback can improve or redirect the agent. Therefore this facility is useful for a deliberately designed diagnostic benchmark, but not automatically a passive measurement of an existing long task. A separate verifier that receives declared artifacts is likewise not an arbitrary snapshot of all intermediate state.

The current [Long-Horizon-Terminal-Bench repository](https://github.com/zli12321/LHTB) makes this especially concrete: its documented modified Harbor harness can continue selected tasks after a completion attempt fails a verifier. Ignoring its custom continuation flag under stock Harbor changes the protocol. Pin task and harness commits together before comparing scores. This was verified from the repository README, not by running that fork.

## Longer-term prefix-observation contribution stages

The following earlier stages are retained for the early-stopping research
direction. They are not the current FAQ-first PR plan described above.

### A. Offline package with no core patch

Suggested working package name: `harbor-efficient-eval` (not created or claimed available).

- Import Harbor trial results and ATIF, plus a clearly separated legacy-trace adapter.
- Produce a provenance manifest and reject impossible cost claims when per-prefix costs are missing.
- Extract strictly prefix-measurable features and replay audit policies against hidden stored outcomes.
- Report the declared target, estimate, interval type, audited fraction, expected/realized replay cost, and assumptions.
- Compare against uniform and stratified full-run sampling, task-selection methods, and deterministic early prediction.

Keep full labels physically outside the policy input object. A replay policy should receive only the data an online controller would have at the decision. An oracle frontier can be useful but must be reported in a separate mode.

### B. Narrow live prototype

Support one agent/environment path with reliable progress observations. Use one checkpoint and a fixed predictor initially. Log the audit probability and draw before deciding whether to terminate. Continued runs finish under the original protocol. Treat early natural completion as an observed full outcome, with its actual shorter cost; do not force every run to incur the nominal checkpoint cost.

The controller should retain the running coroutine/task handle and use a tested cancellation path. Existing cancellation lifecycle events are useful, but do not assume a plugin can safely stop arbitrary trials by mutating private fields. Validate cleanup, cost accounting, retry behavior, output recovery, and downstream status interpretation on the supported path.

### C. Small upstream interface, if maintainers want it

The likely reusable pieces are a progress observation contract and a deliberate-censoring status/result convention. A proposed sidecar decision record would include:

```
trial/task/agent/version identifiers
target full budget and verifier identity
checkpoint and observed-prefix hash
observation time and cost-so-far (with units and missingness)
predictor and policy versions
continuation probability, random draw, cumulative inclusion probability
decision reason: continue / evaluation_censored / naturally_complete
final observed outcome, if available
cleanup and billed cost after the decision
```

This is a design sketch, not a committed Harbor schema. Store statistical results separately from raw verifier rewards. A report must distinguish completed failures, infrastructure errors, policy timeouts, and deliberately unobserved full-budget outcomes. Retried attempts require distinct identities and must not accidentally count as independent tasks.

## Upstream constraints and search limits

Harbor's [contributing guide](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/CONTRIBUTING.md) emphasizes a design RFC for substantial interface/core changes and human ownership of contributions. The practical path is a reviewable prototype and evidence of demand, then a small proposal. No maintainer has been contacted and no acceptance is assumed.

Only the first 100 open issue/PR entries were inspected, not the entire history. Relevant reports include [budget dimensions #3508](https://github.com/harbor-framework/harbor/issues/3508), [streaming docs/version caveat #3488](https://github.com/harbor-framework/harbor/pull/3488), [root/subagent conversion report #3512](https://github.com/harbor-framework/harbor/issues/3512), and [agent-writable log report #3477](https://github.com/harbor-framework/harbor/issues/3477). These are public reports, not independently reproduced bugs. They motivate explicit provenance and version checks; they do not establish that Harbor is unsuitable or that no overlapping contribution exists.
