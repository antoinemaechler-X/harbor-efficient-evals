# Experiments, available data, and the next empirical test

**December 10, 2026.** The [reproduction experiment](../../experiments/harbor-reproduction/README.md) reruns the published single-run comparison with frozen inputs. The [single-task VM result](../../experiments/harbor-reproduction/gpt-oss-gpqa-vm.json) checks deployment, benchmark selection, and grading with the study model. The reported sample savings use the original 198 Nemotron outcomes.

## What has actually been run

The initial offline work below covered synthetic statistical experiments, exact finite enumerations, and public-data schema audits. Subsequent authorized Harbor pilots used paid model calls and Google Cloud; see the [experiment index](../../experiments/README.md). October 11 added real-label replay and a small FAQ factor-model adaptation. Live evaluation-method savings and prefix-predictor efficacy remain unmeasured. Public historical costs are not current price quotations.

### Public-label exploration, 11 October 2026

The [historical replay report](../../experiments/historical-replay/report.md)
is authoritative for the new **11 × 500 SWE-bench** and **5 × 1,319 Marin GSM8K**
banks. It records source exclusions, complete task identities, model/provider
holdouts, fixed-design exact variance, empirical coverage, and historical cost
accounting. Frozen historical correction is useful on every held-out target,
but naive prediction is biased and aggressive Neyman allocation fails under
shift. Exact interval gains are much smaller than the variance improvements:
the joint two-stratum construction below improves mean expected width by about
5.2% on SWE. The public bank is cross-sectional, not a same-run checkpoint history.

For two equally sized historical strata, enumerating and inverting the joint
hypergeometric likelihood-ratio acceptance region avoids the large cost of
summing Bonferroni interval widths. Projecting that region onto total successes
gives a valid fixed-budget bank interval. All **63,001** success-count pairs
were audited, with minimum coverage **95.0217%** for the projected interval.
At 100 of 500 SWE tasks, exact expected full widths are **15.435 points** for
this joint interval, **16.281** for uniform sampling, and **20.059** for the
two-stratum Bonferroni construction. Eight of eleven targets benefit; three do
not. Both sampling designs give each task inclusion probability 0.2, so expected
historical cost matches, while realized costs differ. This is a standard Neyman
construction, not a new theorem, and says nothing about optional stopping or
choosing intervals after seeing outcomes.
[Exact expected widths](../../experiments/historical-replay/results/2026-10-11-joint-exact-expectations/),
[enumerated coverage](../../experiments/historical-replay/results/2026-10-11-joint-exact/validation.json).

The [mathematical follow-up](faq-oracle-check.md) relates FAQ, PPI++, and
cross-PPI under their distinct sampling setups. It also reports an honest
pilot-then-freeze experiment: at a total of 100 distinct SWE tasks, a learned
pilot slope did not improve average error over frozen historical correction.
Counting pilot labels exactly is unbiased but can waste sampling information;
a deterministic recycling weight removes that loss for an unchanged predictor.
These are existing statistical principles adapted and checked locally, not
new claims about the user's without-replacement extension.

The [repeated-outcome analysis](../../experiments/repeated-outcome-replay/report.md)
adds a crucial qualification using 17 cached Marin model conditions, each with
1,319 tasks and 128 recorded attempts per task. At 100 tasks and one sampled
attempt per task, within-task selection contributes a median **92.3%** of total
variance. Historical prediction reduces total variance by only about **5%**,
versus **68%** when all 128 recorded attempts are averaged at each sampled task.
Predicting task means cannot remove randomness in which attempt succeeds.
These calculations concern a fixed recorded attempt bank, not unknown true
success probabilities; cross-model task alignment remains inferred, and the
low flexible-extract scores have formatting/grading limitations. At equal
recorded-label budgets, more distinct tasks wins in this bank, but an exact
counterexample shows that preference is not universal with finite attempt
populations. The separate fresh-attempt formula does favor distinct tasks under
independence and equal per-attempt cost, until a task census.

The [small-bank planning calculation](../../experiments/small-bank-planning/README.md)
answers the small-N question separately: exact finite-bank precision can require
most of a small benchmark, whereas repeated-run uncertainty persists even at a
task census. It also enumerates completion-order bias, motivating immutable
statistical cohorts compatible with a shared resource queue.

### Actual FAQ adaptation and batching sensitivity, 11 October 2026

[Code and configurations](../../experiments/batched-faq-replay/README.md) port
the inspected FAQ implementation's logistic factor objective, AdamW fitting,
hybrid active/uncertainty proposal, covariance update, and mean update to NumPy.
Each of the eleven SWE target columns is excluded from its ten-model historical
fit. Rank 2 and rank 4, regularization 0.1, and policy settings were prescribed
exploratory choices; **this does not reproduce the paper's cross-validation or
published gains**. No embeddings, LLM training, or model calls were purchased.

The final comparisons use 100 with-replacement draws, 1,000 paired randomizations
per target, seed 20261011 plus target index, and frozen inference snapshots for
each batch. Duplicate draws reuse fixed labels. The comparison below is the
**mean of per-target RMSEs**, in percentage points, not an average over a
population of future models.

| Predictor / selection | Rank 2 RMSE | Rank 4 RMSE |
|---|---:|---:|
| Ordinary uniform sampling with replacement | 4.47 | 4.47 |
| Frozen factor predictions, uniform sampling | 2.82 | 2.91 |
| Online factor updates, uniform sampling | 2.91 | 3.52 |
| Sequential full FAQ policy adaptation | 3.06 | 5.96 |
| All 100 planned at first-round predictor/proposal | 2.79 | 2.89 |
| All 100 planned, but original draw-index governors advance | 2.90 | 3.54 |

[Rank 2 results](../../experiments/batched-faq-replay/results/2026-10-11-rank2-paired-schedule/replay_metrics.csv),
[rank 4 sensitivity](../../experiments/batched-faq-replay/results/2026-10-11-rank4-paired-schedule/replay_metrics.csv).
Batch sizes 5 and 20 are also retained. Freezing a whole batch freezes the
annealing schedule as well as the predictor, unless the scheduled-governor
ablation is requested. The initial all-beforehand advantage therefore partly
reflects a nearly uniform proposal. With matched governors, full freezing
still helps on average in these settings, but hurts the shifted GPT-5-mini
target (rank 2: 5.14-point RMSE versus 4.34 sequential). This is not a universal
batching improvement.

Higher rank materially worsens the adaptive policy here while leaving frozen
uniform correction useful. This is evidence of sensitivity in this small-history,
untuned adaptation, not proof that FAQ is inherently worse or that rank 4 should
never be used. Historical-only validation of factors, covariance scale, and
exploration remains necessary. The weakest-model and provider-heldout stress
cases should remain part of that validation.

Inference also matters: sequential rank 2 has **92.37%** mean coverage using
the corrected-increment sample-variance normal interval, versus **84.75%** for
the original Eq. 9 plug-in normal interval; Eq. 9 is negative in 5.14% of these
replays before the upstream-style zero clamp. Rank 4 increment coverage is
89.16%. Frozen-uniform rank 2 coverage is 94.62%. These normal intervals are
approximate, not finite-sample guarantees. The separate mathematical audit
proves the increment variance estimate is unbiased; that alone does not make
a small-sample normal interval valid.

At rank 2, frozen uniform costs a mean **18.12%** of the historical full-run
cost under cached-duplicate accounting; the scheduled frozen proposal costs
**19.53%** and sequential FAQ **19.35%**. All make 100 draws, generally fewer
than 100 distinct acquisitions. These numbers are cost replays of public
submissions, not new invoices, wall-clock measurements, or comparisons at equal
unique-execution cost. The separate SRS study samples 100 distinct tasks and is
therefore the stronger baseline for a no-duplicates deployment.

Seven tests cover gradients, conditional correction identities, full target
support, covariance algebra, no current-batch leakage, and paired scheduled
batch invariance. Independent code review checked the policy/update equations
against the pinned source. The original GPU optimizer, source stabilization
details, and random streams are not bitwise reproduced. Initial development
results are retained separately from the final paired runs.

**2026-10-09 final pilot evidence:** corrected Luna/Codex completed five selected easier tasks (3 passes) and fifteen repeats (React 1/5, risk 4/5, archive 0/5). All 20 finished, with 12 native graded zeros and no final Harbor exceptions; recovered runtime issues and grader/specification ambiguities remain distinct from final exceptions. Provider spend was $8.20324, cumulative TB4 model spend $10.95123; compute/storage separate. The 509 raw files were hash-verified and three credential-bearing files redacted locally. These selected pilots do not estimate general benchmark performance or establish a causal provider effect. [Final results](../../experiments/harbor-tb4/luna-repeat-cloud-results.md), [frozen independent audit](../../experiments/harbor-tb4/audit-2026-10-09/report.md).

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

## Full SWE-bench agentic replay, 11 October

**Completed follow-up, 11 October Pacific / 12 October UTC.** The user's next
comparison is agentic-only. The [source audit](../../experiments/swe-full-replay/README.md)
establishes 2,294 canonical tasks × 17 accepted agent/system submissions, with
15 declared-single-attempt conditions in the primary comparison. Four SWE-agent
configurations and three single-attempt Amazon Q releases provide family
sensitivities; these are model/system releases, not training checkpoints.
Missing/error statuses and metadata conflicts remain explicit. No paid calls or
cloud jobs were launched; public source downloads total 14.0 MB.

At 100 distinct tasks, frozen historical power correction has mean **exact RMSE
2.937 pp versus 4.010 pp** uniform over all 15 target conditions. Median exact
variance ratio is **0.515** (range .423–.757). Using only earlier unambiguous
submission dates gives 12 eligible targets and **3.128 versus 4.148 pp**, median
ratio .552. This supports prediction usefulness despite heterogeneous systems;
it does not validate chronological training-checkpoint tracking. The conservative
observable-status intersection retains 1,372 tasks and gives **2.998 versus
4.201 pp**, median ratio .501. Membership in that intersection uses all conditions,
including future statuses, so even its earlier-predictor comparison is retrospective.
[Exact tables and summaries](../../experiments/swe-full-replay/results/).

The actual FAQ adaptation uses the five latest eligible submissions chosen by
name/date, each held out of the other 14 historical conditions. Rank 2, 2,000
fitting steps and existing schedule settings are predeclared, not tuned against
target performance. Fit once on the full historical bank, then restrict those
same task factors to the predetermined random 500-task subbank. For each target,
budget and bank, six policies use 200 paired randomizations. Results are means
of the five target-specific RMSEs, in percentage points:

| Policy | Full 2,294, 100 draws | Random 500, 100 draws | Full 2,294, 400 draws | Random 500, 400 draws |
|---|---:|---:|---:|---:|
| Uniform with replacement | 4.810 | 4.569 | 2.372 | 2.429 |
| Frozen factor prediction, uniform proposal | 3.449 | 3.329 | 1.696 | 1.655 |
| Sequential FAQ | 3.243 | 3.222 | 1.392 | 1.399 |
| FAQ, batches of 20, advancing schedules | 3.193 | 3.152 | 1.380 | 1.426 |
| Fully preplanned, initial schedule fixed | 3.371 | 3.415 | 1.588 | 1.707 |
| Fully preplanned, advancing schedules | 3.601 | 3.470 | 1.797 | 1.821 |

This larger bank shows useful adaptive gains at 400 draws; batching 20 remains
competitive with sequential updates. Small differences between these two are
Monte Carlo diagnostics, not an established winner. Entirely preplanning is
useful but less accurate here at 400 draws. The 500-task comparison is similar:
**the replay does not support task count alone as the cause of the earlier
weak adaptive results.** Predictor history, target/scaffold distribution and
factor settings remain candidate explanations; this experiment does not isolate
them. Historical-factor fitting on all 2,294 tasks is intentionally held fixed,
so it does not test whether restricting factor training to 500 tasks hurts.

For SRS, all 20 prespecified random subbanks enter the exact size comparison.
At fixed 100-label budget, mean corrected variance on the smaller banks is .859
of full-bank variance. Smaller banks have a finite-population advantage when
each targets its own mean; the exact expectation over all uniform 500-subsets
would be .8365. At a fixed sampling fraction the larger bank permits more labels,
a different comparison. [Derivation](faq-oracle-check.md#8-isolating-task-bank-size-from-predictor-history).
With-replacement FAQ has no corresponding census correction: 400 uniform draws
observe about 367 distinct full-bank tasks, versus 276 in the 500-task bank.
Do not equate draws, distinct task evaluations, runtime, and dollars.

Normal intervals remain approximate: full-bank sequential FAQ mean coverage is
92.6% at 100 draws (one target 89%) and 94.9% at 400 draws. This is not a finite-sample
95% guarantee. Cross-sectional target conditions share models/scaffolds, not
independent experimental replicates. The primary endpoint is the official
full-denominator recorded submission score, including missing/error nonresolution;
new stochastic agent success and measured live cost savings remain untested.

### Ten-task batches, initialization and a locked report

**Completed 11 October Pacific / 12 October UTC.** The follow-up keeps exactly
the previous five target submissions, fourteen historical conditions per target,
2,294 task IDs and official saved-score definition. Factor rank/fit settings and
100/400-budget seeds are unchanged. New budgets are 20/50/100/200/400; eight
policies use 200 paired randomizations. The [planned manifest and raw replicate
arrays](../../experiments/swe-full-replay/results/2026-10-12-batch10-study/) were
written without modifying earlier evidence. The [nine-page report](../../output/pdf/batch-faq-agentic-evaluation-report.pdf)
contains data definitions, batch equations, PNG/SVG figures, per-target results,
confidence limitations and the reproducible protocol.

| Policy | Mean target RMSE, 20 draws | 100 draws | 400 draws |
|---|---:|---:|---:|
| Uniform with replacement | 10.307 pp | 4.810 pp | 2.372 pp |
| Frozen factor prediction / uniform | 7.130 | 3.449 | 1.696 |
| Sequential FAQ | 8.181 | 3.243 | 1.392 |
| FAQ, batch ten / advancing schedules | 8.371 | 3.217 | 1.359 |
| Batch ten / first ten uniform | 8.609 | 3.089 | 1.365 |
| Batch ten / prior covariance ×4 | 10.297 | 3.348 | 1.465 |

At 400 draws, batch-ten minus sequential mean target RMSE is **-0.0324 pp**
with paired Monte Carlo SE **0.0380 pp**; observed results are comparable, not
evidence that one is superior or formally equivalent. Uniform warmup has no
convincing aggregate gain at any tested budget (paired pooled-MSE |z| ≤1.16).
Covariance inflation hurts at twenty draws. Frozen correction is the stronger
observed low-budget baseline, but a policy-switch threshold must be validated
historically before claiming improvement on a new target.

The paper-style width multiplier is deliberately accompanied by coverage:
at twenty draws batch-ten Eq. 9 efficiency is **4.279**, but nominal 95%
coverage is **76.7%**, with **8.8%** negative variance estimates before clamping.
Increment-normal coverage is **87.4%**. At 400 draws both normal constructions
have observed **95.2%** coverage; this is a fixed-bank diagnostic, not an exact
95% theorem. The proved fixed-lambda interval has mean full width **97.8 pp**
there, so finite-sample validity alone does not make it useful. Its derivation,
actual predictable ranges and all failed/empty interval diagnostics are retained.

The [plotting audit](../../experiments/swe-full-replay/PAPER_PLOT_PROTOCOL.md)
also found that the original paper's uniform denominator uses Bernoulli task
inclusion and a Horvitz-Thompson estimate with expected budget B. The present
comparison uses exactly B with-replacement draws and shows an exact SRS control
separately. It is a paper-style figure, not an identical reproduction of its ESS.

Eleven new tests cover exact ten-plus-one-draw path enumeration, correction and
variance identities, warmup accounting, covariance initialization, fixed-lambda
bounds and exact old-policy equivalence. All fifty checked original 100/400 control
rows reproduce within floating-point precision. Independent review recomputed
680 plotted metrics and all 40,000 bound radii. [Verification and sources](../sources/batch10-study-2026-10-12.json).
The statistical batch contract is established for this replay; a rolling
ten-worker executor, genuine new-benchmark factor transfer, and new stochastic
agent attempts still need separate implementation/validation. No paid calls.

## Matched PPI comparison, 12 October 2026

**Completed offline**, using exactly the batch-ten suite: 2,294 SWE-bench tasks,
the same five targets and fourteen histories per target, budgets 20/50/100/200/400,
200 paired randomizations, and seed 20261012. Existing FAQ estimates were reused;
the new computation took 4.76 seconds. The
[protocol and implementation](../../experiments/swe-ppi-comparison/README.md),
[aggregate results](../../experiments/swe-ppi-comparison/results/2026-10-12-matched/aggregate.csv),
and [paired comparisons](../../experiments/swe-ppi-comparison/results/2026-10-12-matched/aggregate_paired.csv)
preserve the complete grid and Monte Carlo errors.

The simplest estimator predicts each task with the mean of fourteen historical
outcomes, then adds the uniformly sampled mean residual:

`estimate = mean(f_all_tasks) + mean(y_sample - f_sample)`.

This is the PPI mean correction with an exactly known finite-bank prediction
mean, also called a control-variate/difference estimator. It needs no target
model fitting. The earlier `frozen_prediction_uniform` already uses this same
correction with FAQ's frozen factor predictor. Thus some of the earlier gains
were already available from prediction assistance without active selection.

Mean of the five target-specific RMSEs, in percentage points:

| Method | 20 draws | 100 draws | 400 draws |
|---|---:|---:|---:|
| Uniform with replacement | 10.307 | 4.810 | 2.372 |
| Historical mean, coefficient 1 | **6.997** | 3.396 | 1.659 |
| Historical mean, history-tuned coefficient | 7.082 | 3.431 | 1.678 |
| Historical mean, same-sample fitted coefficient | 7.200 | 3.415 | 1.659 |
| Historical mean, two-fold crossfit coefficient | 7.298 | 3.407 | 1.658 |
| Frozen FAQ factor predictor, coefficient 1 | 7.130 | 3.449 | 1.696 |
| Sequential FAQ adaptation | 8.181 | 3.243 | 1.392 |
| Batch-ten FAQ adaptation | 8.371 | **3.217** | **1.359** |

The simple correction is better at 20 draws. At 100, its paired MSE difference
from batch ten is only 1.14 Monte Carlo standard errors; at 200 and 400 the FAQ
advantage is clearer. At 400 batch ten has lower empirical RMSE on all five
targets. These are repeated sampling results on this already-inspected suite,
not population-level significance across future models.

Additional coefficient tuning has little room to help here: the post-design
oracle coefficient constrained to [0,1] is 1 for four targets and about 0.980
for the fifth. The history-only rule shrinks to about 0.926–0.932, and estimating
the coefficient from twenty target draws adds noise. This does not establish
that PPI++ or Cross-PPI are generally ineffective: these are **custom scalar
coefficient adaptations** with two fixed predictors, not reproductions of the
papers' full experiments. In particular, the crossfit variant does not train a
new predictor. Its iid draw-fold construction is unbiased; a same-sample
coefficient can introduce finite-sample bias. See
[the mathematical audit](faq-oracle-check.md#10-what-the-implementation-retains-from-faq-and-how-ppi-fits).

Simple correction's approximate normal coverage is 94.1%, 94.0%, and 94.7%
at 20/100/400 draws. Batch ten's **increment-variance** normal coverage is
87.4%, 93.0%, and 95.2%; these must not be confused with the prior report's
separate Eq. 9 diagnostic. Crossfit normal variance ignores a nonzero fold
covariance term and remains explicitly approximate. New conservative
fixed-budget bounds are valid but wide (simple correction mean full width
27.2 pp at 400 draws). Different bound constructions are not a fair measure of
relative estimator efficiency.

Nine new tests passed. Reconstructed frozen-factor and uniform estimates match
the saved controls within 3.3e-16; source and output hashes passed. No inference,
cloud jobs, or new paid model calls occurred. Keep the simple corrected-uniform
baseline in every future comparison; validate any budget-dependent choice on
historical pseudo-targets before using a genuinely reserved target.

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
