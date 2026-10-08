# Harbor: what it supplies and what this project would add

Inspected repository: `harbor-framework/harbor`, commit **17d91f43ffad95d265ed0e32a35d93bc85083516**. Its `pyproject.toml` says 0.23.0, but this is a main-branch snapshot, not evidence every inspected feature exists in the published 0.23.0 package. Source references below are pinned. No Harbor code was modified or executed during this research pass.

## The basic execution model

A task packages an instruction, configuration, environment definition, and verifier; it may include an oracle solution. A trial executes one agent on one task. A job organizes many trials, including configured repetitions. The agent is the complete implementation/scaffold, not just a model name. The verifier turns artifacts or environment state into a reward. ATIF standardizes a representation of the agent's trajectory. [Task documentation](https://docs.harborframework.com/tasks/overview), [ATIF documentation](https://docs.harborframework.com/agents/atif).

This is valuable for the proposed research because it connects statistical results to executable task definitions, final verifier outcomes, trace provenance, and costs. Harbor does not by itself guarantee that a task bank represents a deployment population, that stochastic runs are independent, or that a partially observed trajectory can be scored as though it had completed.

## Source-level extension map

| Component | Verified behavior | Consequence |
|---|---|---|
| [`TrialQueue`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/trial/queue.py#L244) | `submit` returns a coroutine; caller chooses scheduling; queue handles concurrency and retries | An external controller can submit incremental batches. API stability still needs confirmation. |
| [`Job._run_trials_with_queue`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/job.py#L1144) | Submits the remaining configured trials and creates tasks for all of them | Default job execution is not an adaptive task-selection loop. |
| [`TrialEvent`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/trial/hooks.py#L17) | Start, environment start, agent start/end, verification start, end, cancel | Lifecycle events do not constitute a universal per-action observation API. |
| [`BaseJobPlugin`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/models/job/plugin.py#L18) | Job start/end extension points; plugins can register hooks | Suitable for reporting and lifecycle metadata. A generic online stop policy needs more. |
| [`Trial.add_log_callback`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/trial/trial.py#L446) | Structured stdout/stderr chunks with trial and phase metadata | Log chunks are not necessarily semantic completed agent steps. |
| [`sync_trajectory`](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/trial/sync_trajectory.py#L111) | For supported streaming environments and installed agents, polls native session logs and converts ATIF | Live prefixes are possible in a subset of configurations; polling can be stale or incomplete. |
| [`BaseMetric` / reward aggregation](https://github.com/harbor-framework/harbor/blob/17d91f43ffad95d265ed0e32a35d93bc85083516/src/harbor/metrics/base.py) | Metric interface receives rewards; common aggregation maps missing rewards to zero | Deliberately censored runs cannot enter an ordinary mean as missing/zero without changing the target. |

The source tree has evolved beyond some descriptions in `AGENTS.md`; the actual scheduler at this pin is `TrialQueue`, not an assumed `orchestrators/` implementation. Search the checked-out code before designing against an older architectural description.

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

## Proposed contribution stages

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
