# Experiments, available data, and the next empirical test

## What has actually been run

Local code has run only synthetic statistical experiments, exact finite enumerations, and public-data schema audits. No Harbor trial, paid model call, cluster job, outcome predictor training, or live early termination has been run. Public historical costs are not current price quotations.

### Synthetic audit experiments

Code: [simulate_audits.py](../../experiments/statistical-audits/simulate_audits.py), [randomized_audit.py](../../experiments/statistical-audits/randomized_audit.py), [exact_binary_audit.py](../../experiments/statistical-audits/exact_binary_audit.py). Results: [synthetic_audits.csv](../../experiments/statistical-audits/results/synthetic_audits.csv), [break_even.csv](../../experiments/statistical-audits/results/break_even.csv), [manifest](../../experiments/statistical-audits/results/simulation_manifest.json).

Seed 20261005; NumPy 2.3.5; 10,000 repetitions per setting. Bank sizes 89 and 500. For each scenario/bank size, one fixed binary outcome bank is generated, then audit randomness is repeated. This measures conditional finite-bank behavior, not empirical coverage over new agent families or independent random task populations.

All full runs cost one synthetic unit. Every prefix costs 0.1; each run is continued with probability 0.25, so expected cost is 0.325N. The uniform without-replacement baseline completes floor(0.325N) runs: 28/89 or 162/500, slightly cheaper than the audit design's expected cost. Realized audit cost is random; this is not an exactly matched hard-budget comparison.

Scenarios:

- **Informative:** half the tasks have success probability 0.98 and half 0.02; prediction equals that probability.
- **Uninformative:** success probability and prediction are both 0.5.
- **Shifted/overconfident:** predictions remain 0.98/0.02, but the high-prediction group's actual probability falls to 0.35.
- **Rare success:** actual probability 0.02, prediction 0.001.

Methods: augmented randomized audit with approximate normal interval; the same estimate with a conservative fixed-design Hoeffding interval; the same estimate with exact binary stratified bounds; uniform completed runs with approximate or exact hypergeometric bounds; and uncorrected prediction replacement without a CI.

The exact stratified interval defines at most two strata by whether the prediction exceeds 0.5. The common audit probability makes its within-stratum sample uniform conditional on sample size. It inverts hypergeometric tails with a Bonferroni error split. The method is classical and restricted, but makes a useful benchmark for more elaborate inference.

Selected N=500 results:

| Scenario | Audit RMSE | Uniform RMSE | Audit normal coverage | Exact stratified coverage | Exact stratified width | Uniform exact width |
|---|---:|---:|---:|---:|---:|---:|
| Informative | .0108 | .0318 | .8694 | 1.0000 | .0854 | .1297 |
| Uninformative | .0387 | .0324 | .9508 | .9597 | .1559 | .1298 |
| Shifted/overconfident | .0448 | .0271 | .9461 | .9966 | .1728 | .1076 |
| Rare success | .0122 | .0100 | .8366 | .9796 | .0528 | .0430 |

Nominal coverage is .95. Widths are absolute score units. Exact coverage is conservative; these observed rates do not replace the design argument. Normal/Hoeffding widths in the complete CSV are not clipped to [0,1]. The augmented point estimate is intentionally not clipped, preserving its exact unbiasedness identity; it can leave [0,1] in a small sample.

The shifted scenario gives uncorrected prediction replacement roughly +.2446 bias. This is a constructed counterexample, not a replication of any published predictor's error. Both useful savings and failure cases are possible. The analytical IID break-even calculation in [statistical design](statistical-design.md) explains why prefix information must be both early and strong.

At **N=89**, the informative case is much less encouraging for interval efficiency. Audit RMSE is .0273 versus uniform .0786, yet the exact stratified mean width is .3152 versus uniform .3123. Audit normal coverage is only .4314; the rare-success scenario is similarly poor at .4421. These are fixed synthetic banks, so they are not universal lower bounds, but they demonstrate why the project cannot rest on asymptotic efficiency or point-estimate RMSE. Joint exact inference or a better sequential design might improve over the conservative stratum-by-stratum construction; that is a research question, not a completed result.

### Verification

Five tests passed:

1. Exhaustive audit-mask enumeration confirms unbiasedness, variance, and variance-estimator expectation with deliberately wrong predictions.
2. Census outcomes have zero audit variance; impossible missingness and zero inclusion probability are rejected.
3. Cost allocation satisfies an interior budget and square-root allocation identity.
4. Exhaustive hypergeometric outcomes for all population sizes 1–12 verify nominal-or-better interval coverage.
5. Stratified intervals handle a complete census and no observed labels correctly.

These tests verify mathematical implementation properties under the stated assumptions, not the reliability of Harbor integration.

## Data sources inspected

### Official SWE-bench result summaries

Three 500-task `per_instance_details.json` files were downloaded from the [official experiments repository](https://github.com/SWE-bench/experiments). Exact URLs are in the download manifest.

| Historical run | Resolved rate | Sum of reported costs | Per-task cost median | Per-task cost p90 |
|---|---:|---:|---:|---:|
| mini v1.16.0 / Claude Opus 4.5, 2025-11-24 | .744 | $360.62 | $.526 | $1.425 |
| mini v1.17.2 / GPT-5.2 high, 2025-12-11 | .718 | $260.13 | $.320 | $1.255 |
| mini v1.17.1 / GLM-4.6, 2025-12-01 | .554 | $48.31 | $.067 | $.168 |

These files contain final labels, reported costs, and call counts, but not per-prefix costs. They establish heterogeneous historical expense and useful task identities. They do not establish savings from early stopping, total current experiment cost, or a controlled comparison with identical scaffolds.

### Tracebench

Downloaded the [dataset card](https://huggingface.co/datasets/Contextbench/Tracebench) and full 3,316-row manifest. Counts: mini-SWE-agent 1,024; OpenHands 1,242; Terminus2 923; SWE-agent 127. Twenty-five entries lack raw artifact links. The card groups five model families; the manifest contains six literal model labels because DeepSeek labels differ.

The smaller “verified” split is intentionally selected using trajectory length and error patterns. Do not use it as an unbiased sample of a benchmark's task outcomes. The full split also requires provenance and inclusion checks; “full” is a dataset label, not proof of complete coverage of each agent–task bank.

Downloaded two small archives selected by outcome and at least 20 steps: a 49-step success and a 94-step failure. This is a schema inspection, not a representative sample. Both contain older episode-level prompt/response/debug logs and **no ATIF `trajectory.json`**. Some debug content is serialized rather than nested JSON. An importer must normalize it and reconstruct a supported cost/time sequence before replay. No archived code was executed and the archives were inspected without blindly extracting their paths.

Manifest `stages`, `incorrect_stages`, final `solved`, total `step_count`, and full-trace annotations contain future information. Do not hand these fields to the prefix policy. They can serve as outcomes or post-hoc diagnostics, clearly separated from online features. Avoid copying incidental headers or credential-related fields into normalized feature data.

### Other sources

- [Community SWE-bench trajectories](https://huggingface.co/datasets/tarsur385/swebench-verified-trajectories): card inspected; full corpus not downloaded. Promising native mini-SWE traces, but provenance, permissions, completeness, and version matching still need checking.
- EarlyEval's released example probabilities are illustrative; no efficacy experiment should use them as model outputs.
- The Terminal-Bench experiments repository tree was inspected; a repository's existence does not imply that a complete raw trajectory bank was found there.
- [Marin](https://openathena.ai/projects/marin/) may help with open models or experiments, but a suitable Harbor trace bank was not established from the supplied page.
- Long-Horizon-Terminal-Bench is a possible live testbed only after pinning its modified continuation protocol. Dense grading components are not automatically valid prefix measurements.

All machine-readable audit outputs are in [public_data_audit.json](../../experiments/data-audits/results/public_data_audit.json). The two sampled trace identifiers are preserved in `research/sources/`.

## Proposed empirical protocol

### Phase 1: establish a trustworthy replay bank

Choose one coherent suite/scaffold/version slice before broadening. Build a manifest keyed by task version, agent/model/scaffold, budget, seed/attempt, verifier, and artifact hash. Join only matching official outcomes; report missingness and exclusions. Retain failures and timeouts. Split at the task or task-family level so prefixes from the same task cannot cross the training/test boundary.

For prediction generalization, additionally hold out agents, model families, or scaffold versions. A random split of millions of steps from the same few trajectories would be severe leakage. If enough chronological history exists, use a forward-in-time evaluation. Report which axis is actually held out rather than conflating all forms of generalization.

Define checkpoints by quantities observable online: elapsed billed cost, elapsed execution time, or completed action count. “At 20% of the final trajectory” is an oracle condition unless final duration was already known. Naturally completed runs before a checkpoint contribute their observed final label and actual cost.

### Phase 2: start with cheap predictors and strong baselines

Use prefix-only action/tool/error counts, repetition indicators, available token/cost statistics, and possibly compact text features. Start with logistic or tree predictors. Add an LLM judge only if its cost yields additional statistical value. Do not use reference solutions at deployment unless that access is part of the declared use case; measure such features separately.

Required baselines:

1. Full bank and uniform full-run sampling; exact finite-population intervals where applicable.
2. Difficulty/category/cost-stratified full-run sampling.
3. Historical-score prediction assistance / FAQ-style selection, with the user's without-replacement method where appropriate.
4. Deterministic early outcome prediction modeled after EarlyEval, evaluated for score bias and rank errors.
5. Constant-probability audits; prefix-stratified exact audits; cost-aware audit probabilities; robust or uniform-mixture allocation.
6. An oracle frontier using future labels/costs, explicitly labeled unattainable, to test whether further predictor work could matter.

For agent comparisons, estimate paired score differences directly and compare with two independent score estimates. Shared task identity can reduce variance even when the underlying model randomness cannot be coupled.

### Phase 3: measure inference, cost, and robustness together

Primary outcomes: cost to a prespecified interval width or regression decision; empirical coverage under repeated randomized replay; score RMSE/bias; false regression/false reassurance rates; and actual compute/cost/time. Include preprocessing and judge overhead and specify how reusable training expense is amortized.

Repeat audit randomization enough to resolve the desired coverage tolerance. At 10,000 repetitions, the Monte Carlo standard error near 95% coverage is about 0.0022; it does not capture uncertainty in which task bank or agent family was chosen. Give uncertainty across held-out banks/families separately.

Stress tests: small banks; highly imbalanced outcomes; adversarially shifted predictions; corrupted/missing prefix costs; long expensive failures; infrastructure errors; task and scaffold shifts; rare influential residuals. Distinguish fixed-budget intervals from any later anytime method. Run stopping policies only with an appropriate sequential proof or report them as empirical heuristics.

### Phase 4: a bounded live validation

After a cost pilot, choose a modest task subset and one supported Harbor agent/environment. Log every continuation draw before the outcome, keep selected runs uninterrupted, and verify intentional censoring does not change the ordinary completed-run reward semantics. Compare actual billed cost with replay estimates, including observation delay and cleanup. Use randomized batch boundaries initially to avoid selecting only fast-finishing results.

A live pilot checks execution and cost fidelity; it is not large enough by itself to certify 95% coverage. The main statistical study can use replay, with its narrower finite-bank claim clearly stated. Broader stochastic-agent claims require repeated real trajectories or justified additional modeling.

## Proposed decision rules

Treat these as pre-experiment goals to negotiate, not results: aim for at least 20% lower cost at comparable valid precision on two held-out settings; report negative settings openly; investigate any coverage shortfall beyond Monte Carlo error; and require reasonable replay/live cost agreement. If a simple stratified full-run baseline wins once all costs are counted, retain that finding and pivot toward paired regression evaluation or a better-defined trace diagnostic.
