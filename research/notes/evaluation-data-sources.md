# Potential historical evaluation data sources

Updated 12 October 2026. Purpose: find historical **model/checkpoint × task × attempt outcomes** to test whether historical information can reduce future evaluation costs under statistical guarantees. This summarizes dated public-source investigations; it is not an exhaustive inventory.

## Muse Wonder release: public outcome audit, 12 October

**The strongest new bank is DeepSWE v1.1: 31,617 public trials across 70
model/effort configurations, 28 model names, and 113 tasks.** The downloaded
snapshot predates Muse Wonder. It supplies substantially more historical model
diversity and real repeated outcomes than our earlier bank, but remains a small
task population. No paid inference or cloud jobs were launched.

Meta's [release](https://research.meta.ai/blog/muse-wonder) links a
[model card](https://research.meta.ai/static/muse-wonder-model-card), whose
pages 4–6 identify result providers and metrics. This matters: the scorecard's
**AutomationBench-AA metric is strict completion**, while AA's default headline
gives guardrail-gated partial credit. Its **GDP.pdf source is Surge**, whose PDF
ingestion and judge differ from AA's implementation. Some coding comparisons
mix third-party measurements and provider-reported results. Source URLs,
retrieval hashes, repository revisions, and explicit unknowns are in the
[dated audit](../sources/muse-wonder-benchmark-audit-2026-10-12.json).

| Evaluation / exact scope | Task count and execution limits | Public outcomes found in this audit |
|---|---|---|
| DeepSWE v1.1 | 113 tasks. A pinned example has 3-hour agent / 30-minute verifier caps; a universal historical cap was not established. | Downloaded **31,617** trial records; **37 configurations / 22 models** have four scored attempts on every task. [Saved bank](../../experiments/deepswe-public-replay/README.md). |
| Harvey LAB-AA v1.1 | 120 private tasks; 200 turns in AA's Stirrup protocol; wall-clock cap unverified. | Aggregate leaderboard and five examples, not a verified complete outcome matrix. [AA methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking). |
| Vals Finance Agent v2 | 450 private test questions; three runs; 2-hour limit, timeout scores zero. Public examples: 27; licensed validation: 450. | Open harness/examples; private scored test. Partial credit and All-Pass are separate. [Vals protocol](https://www.vals.ai/benchmarks/fabv2). |
| AutomationBench-AA / dataset v1.0.6 | 657 private tasks, one run, 50-turn cap; no wall-clock cap established. Public Zapier alternative: 600 scored tasks plus 200 unscored simple tasks. | Public task code and aggregate baselines; no stored model-by-task outcomes verified in the inspected repository. [Zapier repository](https://github.com/zapier/AutomationBench), [AA evaluation](https://artificialanalysis.ai/evaluations/automationbench-aa). |
| Agents' Last Exam, Meta Linux subset | Meta reports 105 tasks. Original paper uses a 5-hour cap and grades artifacts left at timeout. Its 103-task ALE-CLI and 150-task public pool are distinct scopes; Meta's exact cap/revision is unverified. | Public framework/tasks; trace library redirected to verification, so a complete matrix was not acquired. [Paper appendix D.2](https://arxiv.org/html/2606.05405v1), [trace access](https://agents-last-exam.org/trace-access). |
| GDP.pdf, Surge implementation | 100 tasks, five attempts per task; no wall-clock cap established. A single-turn document evaluation, not a tool-using agent rollout. | Public harness and aggregate results; linked HF dataset page/API returned 401 anonymously. No stored results in the inspected harness tree. [Harness](https://github.com/surge-ai/gdp-pdf), [paper](https://arxiv.org/html/2607.11192v1). |
| JobBench main | 65 tasks, 35 occupations. Current runner defaults: OpenCode 2 hours, Claude Code/Codex 1 hour; Meta override unverified. | Public tasks/harness and occupation aggregates; complete task-level outcome bank not verified. Weighted task reward, not rubric-count pooling. [Protocol](https://github.com/Job-Bench/job-bench-eval/blob/660b33a86ed032559df0b2fdc1ad38cf7ceb83f3/eval/README.md). |
| DRACO | 100 tasks; execution cap unverified. Paper's five repeats are **judge repetitions**, not five agent attempts. | Public questions/rubrics; no model outcome files in the pinned HF inventory. [Dataset](https://huggingface.co/datasets/perplexity-ai/draco), [paper](https://arxiv.org/html/2602.11685v1). |
| OSWorld v2.1 | 108 workflows. Human completion times are not model runtimes; Meta execution cap unverified here. | Distinct from Harbor's older 361-task OSWorld-Verified package; see [registry audit](../sources/muse-harbor-inventory-2026-10-12.json). |
| Terminal-Bench 4.0 / AA | 66 tasks; three repeats, 500 agent steps; upstream task caps apply. Current task caps are not measured means. | Public task package; see [registry audit](../sources/muse-harbor-inventory-2026-10-12.json). |
| SWE-Marathon | 20 tasks in Harbor's v1.1 package; long task-specific budgets. | Public package; external-result harnesses vary. See [registry audit](../sources/muse-harbor-inventory-2026-10-12.json). |
| ProgramBench | 200 tasks in Harbor package v1.0.1; headline is rollout fraction passing ≥95% of tests. Runtime unverified. | [Saved public heatmap](../../experiments/programbench-public-audit/README.md): 25 conditions × 200 tasks, 4,980 numeric cells and 20 preserved missing cells; 12 complete conditions. No Wonder column; submission protocol audit remains incomplete. |

FocusBench, MemoryBench, VBT, and the Personal Superintelligence Index are
internal evaluations or a composite in the card; no public task-outcome matrix
was linked or verified. A missing matrix in the inspected sources is a bounded
search result, not proof that unpublished or gated data does not exist.

ProgramBench is a second actual downloaded outcome source, with partial
test-pass rates and a candidate binary `score >= 0.95` matrix. The pinned
registry compiler confirms this near-resolved definition, but its ignored-test
filtering and preserved website entries prevent claiming a raw submission
reproduction. Attempt identity, scaffold versions, missing-cell causes and
model-family grouping remain to audit before replay. The documented JSON
endpoint returned 404; extraction uses the [published task heatmap](https://programbench.com/tasks/).
See the [source ledger](../sources/programbench-audit-2026-10-12.json).

### DeepSWE bank: accepted evidence and limitations

Datacurve's [public trial table](https://deepswe.datacurve.ai/artifacts/v1.1/trials.json)
contains 31,462 scored attempts and 155 excluded errors. Recomputed counts and
pass rates match **all 70** rows of its
[22 September leaderboard snapshot](https://deepswe.datacurve.ai/artifacts/v1.1/leaderboard-live.json).
The [extractor and five tests](../../experiments/deepswe-public-replay/README.md)
preserve raw rewards and normalize only the publisher's explicit scored
pass/fail disposition. Six included rows have a null `score_value`; none is
silently inferred from absence. Provider/verifier errors remain excluded;
agent timeouts and context failures count as failures under the stated endpoint.

The saved complete matrix is **113 × 37 configuration means**, each averaging
four recorded outcomes. A companion attempt bank preserves all four binary
scores; 34 configurations also have four nonmissing raw rewards on every task.
Five Astra effort configurations come from `verified_openai_handoff`, while
65 configurations use `trial_summary`. Most rows lack a whole-bank run ID, so
our local attempt ordinal is **not** a synchronized replicate label. The
bank predates Wonder, and source filtering, protocol provenance, missingness,
and repriced cost estimates remain relevant. Future replay should hold out all
efforts of each target model together and state whether its target is a fixed
recorded-attempt bank or fresh stochastic performance. Repeats do not turn
113 tasks into thousands of independent tasks.

Separately, the [Harbor public-job audit](../../experiments/harbor-public-deepswe/README.md)
saved **1,017 trials = 113 tasks × three scaffolds × three repeats**, all Astra
xhigh, with 1,016 binary rewards and one verifier timeout preserved as missing.
Those jobs test scaffold/attempt variation, not model diversity; one Codex job
mixes two CLI versions. Their mean recorded trial lifecycles are about 13–16
minutes, not an eight-hour or three-hour mean inferred from timeout caps.

## Where to start

**User scope clarification, 11 October:** prioritize agentic tasks with actual
tool/environment interaction. The larger QA matrices below are methodological
background, not the requested next empirical target. Full SWE-bench is now
audited and replayed: 2,294 tasks × 17 accepted agent/system submissions, 15 in
the declared-single-attempt primary cohort. Additional leads remain below.

**QA inventory, verified 11 October; deprioritized by user:** FAQ's own released archives are
already in the local pinned checkout. Direct CSV inventory confirms
**12,032 MMLU-Pro questions × 2,212 historical / 2,213 held-out model-result rows**,
and **9,574 BBH+GPQA+IFEval+MATH+MuSR questions × 2,211 / 2,212 rows**.
These are substantially larger on both axes than the new SWE replay. The
upstream `M1.csv`/`M2.csv` files contain the full-observation versions; no new
model execution is required. This check establishes dimensions and availability,
not unique model-family independence, exhaustive label validation, or reproduced
FAQ/batching results. They are conventional LLM questions, not Harbor tasks.
[Source](https://github.com/skbwu/efficiently-evaluating-llms/tree/10f05caa56ee553f2a3e31195a7313e13922a71b/data/processed),
[local inventory and hashes](../sources/faq-large-bank-inventory-2026-10-11.json).

The user's task-count hypothesis should be tested by crossing **bank size**
(e.g. 100/500/2,000/full) with **historical model count** (e.g. 10/100/1,000),
using fixed upstream splits and historical-only tuning. Report both fixed query
budgets and fixed sampling fractions. Merely enlarging the bank at a fixed
100-query budget does not remove rare-residual interval failures; small banks
also favor SRS through its finite-population correction. This large-bank batching
comparison was proposed but is no longer the requested next experiment. Apply
the same two-axis ablation principle to a sufficiently large agentic bank.

For immediate agentic offline work, use the **2,294-task × 15-condition full SWE-bench primary bank** and the **500-task × 11-model mini-SWE-agent v2.0.0 bank**. The latter holds scaffold version more tightly; the former supports a matched task-count comparison with heterogeneous model/system histories. Both completed replays show historical predictive signal with inference caveats. For the intended chronological Harbor study, **Luke Lee's Snowball outcome tables remain the closest match** and still need an export. No collaborator has been contacted.

| Priority | Source | What makes it useful | Access/status |
|---|---|---|---|
| Ready now | Full SWE-bench agent submissions | 2,294 IDs × 17 accepted conditions, 15 declared single attempt; four SWE-agent configurations and three single-attempt Amazon Q releases | Audited and replayed 11 Oct; official score endpoint plus status-restricted sensitivities. Model/system releases, not training checkpoints |
| Ready now | SWE-bench Verified, mini-SWE-agent v2.0.0 | 500 task IDs × 11 accepted model conditions, labels and reported per-task costs | Downloaded 647 KB; fixed-bank replay completed 11 Oct; two source anomalies excluded explicitly |
| 1 | Luke Lee's Snowball Harbor experiments | Same tasks across SFT checkpoints, RL variants, and repeated attempts | Experiments documented; request outcome export from Luke |
| 2 | Marin's internal evaluation store / pretraining logs | Potentially much larger chronological histories than individual releases | Ask evaluation/pretraining maintainers for an inventory and export |
| 3 | OpenThoughts Qwen3-8B training ablations | 18 model variants, 87 shared task IDs, 4,723 distinct attempts | Downloaded; many timeout labels need scoring clarification |
| 4 | Delphi conventional math evaluations | Complete five-model GSM8K matrix; larger nine-base-model pass@k bank | Downloaded; good public pilot, limited temporal history |
| 5 | Snowball mixed-RLVR and newer sweeps | Actual repeated checkpoint evaluations | One eight-checkpoint sequence downloaded; other raw histories need requesting |

**Count models, tasks, and attempts separately.** Thousands of conversation rows may represent only hundreds of attempts. Multiple endpoint IDs need not mean multiple models. Different training recipes are not consecutive checkpoints of one run.

## Larger agentic banks: scope clarification, 11 October

Full SWE-bench below is now a completed matrix audit and replay. Other rows remain
availability checks from primary project pages and existing Marin notes. No paid
evaluation, bulk trajectory download, or collaborator contact was performed.

| Candidate | Scale and available evidence | What must be verified before replay |
|---|---|---|
| **Full SWE-bench** | Completed: 2,294 canonical tasks × 17 accepted agent submissions; 15 declared single attempt. Six RAG-only columns excluded, one inconsistent agent report excluded. | Official full-denominator submission score includes nonresolution for missing/error cases. Status-restricted primary intersection is 1,372 tasks. Model/scaffold/grader revisions heterogeneous; no training-checkpoint claim. [Audit/replay](../../experiments/swe-full-replay/README.md) |
| **Marin / R2E-Gym screening** | Earlier documented comparison has 2,299 common tasks, two models, eight-attempt records. | Obtain actual outcome export; these tasks were screened for training, not untouched test data. Two models limit historical factor learning. |
| **Nebius SWE-agent trajectories** | Card reports 80,036 attempts; viewer exposes three model labels, task IDs, binary `target`, and exit statuses, including successes and failures. | Count distinct tasks and their cross-model overlap; recover model/checkpoint and protocol identity; establish sampling/search/training-selection effects. 80,036 is not a task count. |
| **Nebius OpenHands trajectories** | Card reports 67,074 trajectories from Qwen3-Coder-480B with OpenHands v0.54.0, and 3,792 distinct resolved issues. Includes `resolved` and `exit_status`. | Total unique task count and repetition structure need audit. One generating model, so this is primarily a repeated-attempt/trajectory resource, not established multi-model history. The resolved-issue count is not the total task count. |
| **SWE-rebench-V2** | 32,079 executable issue tasks across 20 languages, with environment images and tests. | This release is a task/environment dataset; a complete matched multi-model outcome bank has not been verified. Large task count alone does not permit free evaluation replay. |

Primary pages: [SWE-bench size](https://www.swebench.com/),
[full submission inventory](https://github.com/SWE-bench/experiments/tree/main/evaluation/test),
[SWE-agent example](https://github.com/SWE-bench/experiments/tree/main/evaluation/test/20250227_sweagent-claude-3-7-20250219),
[Nebius SWE-agent](https://huggingface.co/datasets/nebius/SWE-agent-trajectories),
[Nebius OpenHands](https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories),
[SWE-rebench-V2](https://huggingface.co/datasets/nebius/SWE-rebench-V2).
R2E-Gym's source and access boundary are in the Luke Lee section below.

**Completed result, 11 October:** frozen historical correction on all 15 full-bank
targets reduces mean exact RMSE at 100 tasks from 4.010 to 2.937 pp. Five selected
targets with 14 histories each give sequential FAQ mean RMSE 1.392 pp at 400 draws,
versus uniform 2.372; the same fitted histories on a random 500-task bank give
1.399 pp. This does not support task count alone as the earlier bottleneck.
[Methods, full tables and limits](experiments-and-data.md#full-swe-bench-agentic-replay-11-october).
Pinned sources, flags, hashes and canonical-ID provenance live in the experiment's
`results/`; the earlier [availability snapshot](../sources/agentic-large-bank-leads-2026-10-11.json)
is preserved as a dated lead inventory, not overwritten with new claims.

The aim is to hold agent protocol and target definition stable while varying
task-bank size, using historical rows only for fitting and tuning. A larger
agentic bank with only a few generating models still cannot isolate the effect
of historical model count without additional data. Training traces selected for
success must not be treated as a representative evaluation bank.

## Public SWE-bench bank and replay, 11 October

The [official source tree](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified) contains 13 v2.0.0 submissions at the inspected commit. Eleven have the same 500 IDs, one attempt per task, and per-instance resolution rates matching metadata. GPT-5.2-Codex lacks a per-instance table; Gemini-3-Pro's table is all false despite a 69.6% metadata score. Preserve these exclusions rather than treating either as zero performance. The official [protocol description](https://www.swebench.com/verified) distinguishes v1 from v2, so this bank does not pool those scaffold versions. Raw outcomes are official `resolved` booleans; compact tables cannot separate infrastructure errors from graded failures.

Historical-only mean predictions with randomized residual correction have a median exact design variance ratio **0.350** versus uniform sampling; excluding all same-provider models yields **0.363**. This is strong feasibility evidence, not an adaptive FAQ reproduction or live savings claim. Historical Neyman allocation fails under shift: one target has **3.06×** uniform variance and **50.45%** nominal 95% normal-interval coverage at 100 labels. Conservative bounds protect coverage but often lose the variance advantage. [Report and methods](../../experiments/historical-replay/report.md) · [source audit](../../experiments/historical-replay/results/swe_source_audit.json) · [immutable manifest](../sources/historical-replay-2026-10-11.json).

The **11 October** exact-interval follow-up used both accepted binary banks to
compare two, three, and five historical strata at 100 labels. Two proportional
strata reduced conservatism, but their mean full widths were **20.07 points on
SWE / 20.33 on Marin**, still wider than exact uniform's **16.28 / 17.71**; every
Bonferroni stratified design lost on all 16 targets. This is a limitation of the tested
Bonferroni construction, not absence of predictive signal. The conditional
fixed-budget guarantee remains distinct from approximate normal intervals and
adaptive stopping. [Paired results and definition](../../experiments/historical-replay/report.md#fewer-strata-do-not-close-the-exact-interval-gap).

A separate exact joint likelihood-ratio confidence region, projected onto the
total score, partly fixes that conservatism for the same two-stratum SWE design.
All 63,001 possible stratum-success pairs pass a coverage audit. Exact expected
full width is **15.435 points**, versus exact SRS **16.281** at 100 labels;
eight of eleven targets benefit, with equal expected task and historical dollar
cost. This is a standard fixed-budget exact construction, not FAQ reproduction,
optional-stopping validity, or measured live savings. [Construction and exact
expectations](../../experiments/historical-replay/report.md#joint-exact-inversion-recovers-a-modest-useful-gain).

## 1. Luke Lee: Snowball agent post-training

**Evidence:** [experiment thread](https://github.com/marin-community/marin/issues/9225), [resolved launch configurations](https://gist.github.com/lukedhlee/d152f86a58e8619a988361e1502f9e55), [figures, configurations, and task splits](https://gist.github.com/lukedhlee/f50158cdcffb2a6367d26f63432a3f2a).

- Uses **Harbor + Terminus-2**; evaluates **100 SWE-bench Verified tasks and 89 Terminal-Bench 2 tasks**.
- Across the thread, we reconstruct approximately **18 Snowball model/checkpoint variants**, usually **1–3 attempts per task**, approximately **6,800 planned benchmark attempts**. These are reconstructed counts, not a verified file inventory; additional probes and retries are separate.
- The clearest chronological SFT sequence is **starting model → steps 172 → 344 → 517 → 1,034**, with respectively **3, 2, 2, 3, 3 attempts/task**. That is approximately **2,457 planned attempts** on the 189 tasks. [Checkpoint progression table](https://github.com/marin-community/marin/issues/9225#issuecomment-5765540707).
- Separate R2E-Gym screening compares two models on **2,299 common tasks with eight-attempt records**: potentially **36,784 attempts** if complete. This screening selects training tasks; it is not an untouched held-out benchmark. [Screening description](https://github.com/marin-community/marin/issues/9225#issuecomment-5777718831).

Luke writes: “Job directories and traces are on JSC Jupiter; happy to attach any trial.” **JUPITER is a supercomputer at the Jülich Supercomputing Centre**, not a public dataset host. Its files require authorized access. [System](https://www.fz-juelich.de/en/jsc/systems/supercomputers/jupiter) · [Access documentation](https://apps.fz-juelich.de/jsc/hps/jupiter/access.html).

**Ask Luke for:** all task-level outcomes for the progression above, then the broader checkpoint/recipe comparisons and screening tables. Request complete runs including errors, not selected successful traces. Full trajectories are optional initially. Preserve differences in concurrency, sampling, context limits, and summarization settings; not every reported comparison used identical settings.

## 2. Marin pretraining and the central evaluation store

The ideal pretraining case remains **per-question evaluations at successive checkpoints of the same training run**. We have not verified a public download of that full history. That does not establish that it is absent internally.

| Lead | Public evidence / what is known | What to request |
|---|---|---|
| Delphi pretraining | [Model collection](https://huggingface.co/collections/marin-community/delphi) exposes 88 base-model repositories; [blog data](https://huggingface.co/datasets/marin-community/delphi-blog-data) includes a 78-row aggregate MMLU/HumanEval/GSM8K table | Per-item results across intermediate checkpoints, seeds, and scales; evaluation frequency and task revisions |
| Historical Delphi eval suite | [Pinned script](https://github.com/marin-community/marin/blob/259ac2dae0aac369374b4bf138be767d1bb5a3b3/experiments/exp1337_eval_suite.py) selects latest checkpoints | Whether earlier checkpoint evaluations were retained elsewhere; script alone is not evidence of a dense history |
| GDsuite / Will Held | [Release](https://huggingface.co/datasets/WillHeld/gdsuite-delphi-result) advertises raw outputs, but inspected revision listed only README, summary, and Git attributes | Ask Will Held for advertised raw per-item outputs and original evaluation logs |
| Mixture-training swarm | [Issue 5247](https://github.com/marin-community/marin/issues/5247) documents a 242-run swarm and benchmark evaluation work | Ask Calvin Xu / experiment owners for per-item outcomes. The reported metric matrix is not a question-level matrix |
| FineStore / evaluation dashboard | [Evaluation documentation](https://github.com/marin-community/marin/blob/main/experiments/evaluation/README.md) describes normalized samples and Harbor trajectory steps; dashboard required sign-in | Ask evaluation maintainers for available benchmark/model/checkpoint counts and an outcome-table export |

**Why contact people:** code, model weights, aggregate results, and trial-level records are different releases. We found no evidence of a general decision to withhold everything else. Internal exports may solve the access gap directly.

## 3. OpenThoughts / OpenThoughts-Agent

[Project](https://www.open-thoughts.ai/) · [Agent project](https://www.open-thoughts.ai/blog/openthoughts-agent) · [Evaluation infrastructure](https://github.com/open-thoughts/OpenThoughts-Agent#eval-lifecycle--result-uploads).

Their agent project reports over 100 controlled training experiments. Its infrastructure records individual attempts in Supabase and supports Hugging Face trace uploads. The repository identifies **Negin Raoof as an evaluation contact**. Ask the team for a canonical export and model/run mapping, rather than assuming every Hugging Face upload is complete.

### Verified public download audit

We downloaded **48 repositories / 1.55 GB of Parquet**, a targeted sample. **22 were empty.** A benchmark search reached the API's 1,000-result limit; this is not 1,000 verified models.

| Dataset group | Verified contents | Limitation / next action |
|---|---|---|
| Qwen3-8B 100K-training ablations | **18 distinct model identifiers; 4,723 attempts; 87 task IDs shared across all models; usually 3 attempts/task** | Training-recipe variants, not a chronological series. Verify task revisions and protocol consistency |
| Outcome detail for those 18 variants | **1,422 numeric failures, 337 successes, 2,304 AgentTimeoutError, 660 SummarizationTimeoutError** | Only 17 tasks have a numeric result for every model. Recover verifier scores and intended timeout treatment before claiming a complete accuracy matrix |
| NL2Bash epoch-labelled series | Six nonempty model releases labelled **1, 2, 4, 8, 16, 32 epochs**; **85–86 tasks, 3 attempts/task** | Conversations and identifiers are present, but scores are absent. Confirm lineage and obtain outcomes |
| GPT-5-nano TB2 | **258 distinct attempts, 86 tasks, 3 attempts/task** | 330 exported rows include multiple episodes; 151 attempts carry timeout labels |
| Qwen3-8B TBLite | **567 distinct attempts, 99 tasks**, fractional scores included | Two hosted endpoint IDs do not establish two distinct models; not yet a historical multi-model bank |

Direct examples: [Qwen3-8B ablation with 267 attempts](https://huggingface.co/datasets/DCAgent2/eval-laion_100k_beta2_0.998__Qwen3-8B_DCAgent2_terminal_bench_2), [NL2Bash epoch 2](https://huggingface.co/datasets/DCAgent2/dcagent2-terminal-bench-2-penfever-nl2bash-2ep-restore-hp-20251117-143822), [GPT-5-nano](https://huggingface.co/datasets/DCAgent2/eval-terminal-bench-2.0-gpt-5-nano-2025-08-07-20260113_145348-traces), [TBLite](https://huggingface.co/datasets/DCAgent2/eval__openthoughts-tblite__qwen3-8b__lambda-traces).

The **11 October** partial-identification check makes this limitation quantitative: equal-task means on 87 common task names have bounds **52.9–71.3 percentage points wide** when unscored attempts remain unknown in `[0,1]`; every pair overlaps. [Bounds](../../experiments/historical-replay/results/openthoughts_partial_identification.json). Numeric-only averages or timeout-to-zero conversions answer different questions.

**Other OpenThoughts leads:**

- [TBLite](https://www.open-thoughts.ai/blog/openthoughts-tblite) is a 100-task Harbor benchmark intended for repeated development evaluations. Ask for the full model × task × attempt bank behind the leaderboard and training ablations.
- [Older reasoning-model evaluation release](https://www.open-thoughts.ai/blog/ot3-experiment-data): the downloaded [score CSV](https://huggingface.co/spaces/mlfoundations/OpenThoughts_data_explorer/blob/main/comprehensive_benchmark_scores.csv) has **2,412 model-labelled rows**, but benchmark averages rather than per-question outcomes. Ask for underlying Evalchemy sample logs.
- SFT datasets, AgentTrove, and TaskTrove contain training traces/environments. Their existence alone does not establish repeated held-out evaluation coverage.

## 4. Delphi math evaluation releases

**Delphi is a model family spanning pretraining and post-training.** The nine-base-model and five-model releases are separate experiments: the five are not five selected from the nine.

| Source | Verified data | Suitable use / caveat |
|---|---|---|
| [Full Delphi archive](https://huggingface.co/datasets/penfever/delphi-rl-scaling-laws-6279-evals) | **Nine pretrained base models, 447M–9.7B**, each with **1,319 GSM8K, 500 MATH500, 30 AIME24 items; 128 samples/item** | Different model scales at endpoints, not successive training checkpoints. Extracted answers and success counts, not full reasoning traces |
| Same archive, broader set | **24 GSM8K, 23 MATH500, 27 AIME24 model directories**, including base, midtrained, and external baselines | Heterogeneous coverage; advertised experiment/model counts do not guarantee complete per-item files |
| [25B Stage-E archive](https://huggingface.co/datasets/laion/delphi-1e23-25b-stageE-rl-eval-artifacts) | **One SFT baseline + four RL variants**; complete **1,319 × 5 GSM8K flexible-extraction correctness matrix** | Strong small pilot. Two grading-filter rows reuse each completion, not independent attempts. MATH500 files lack explicit correctness, and one RL arm trained on MATH500 |
| [Qwen3 pass@k baselines](https://huggingface.co/datasets/penfever/delphi-6279-qwen3-base-passatk-evals) | Four sizes on MATH500/AIME24, three on GSM8K; 128 samples/item | External baseline models; extracted-answer/count format |

[Base-model protocol/results](https://github.com/marin-community/marin/issues/6279#issuecomment-4792114956) · [25B experiment provenance](https://github.com/marin-community/marin/issues/6279#issuecomment-5032112220).

Base-model math scores are low and affected by answer-formatting/grading behavior. Ask **Benjamin Feuer (penfever)** for canonical grading details, more checkpoint histories, and complete raw coverage across the scaling experiments.

On **11 October**, cached archive inspection verified 17 complete GSM8K columns with the same recorded protocol (nine bases, eight midtrained endpoints, 128 completions/item). All gold-answer sequences match the separate Stage-E `doc_id` anchor and counts reproduce aggregates, but the count files lack prompt/document hashes. The [audit](../../experiments/historical-replay/results/delphi_pass128_feasibility.json) preserves that inferred-identity caveat. Separately, the clean five-model binary Stage-E matrix produced median corrected/uniform variance ratio **0.182** in [completed replay](../../experiments/historical-replay/report.md); the two data types were not pooled.

A distinct [repeated-outcome analysis](../../experiments/repeated-outcome-replay/report.md), also completed **11 October**, uses the 17 count columns as fixed task × recorded-attempt populations. With 100 tasks and one randomly sampled recorded attempt/task, within-task sampling contributes median **92.30%** of unassisted variance. Historical correction has median total-variance ratio **0.950** in that setting, compared with **0.320** when all 128 attempts per sampled task are averaged. This quantifies the danger of translating task-average efficiency into single-attempt efficiency. A full task census still leaves attempt uncertainty. These are exact recorded-bank calculations, not estimates of true task success probabilities or Harbor savings.

## 5. Additional Snowball/Marin sources

| Source | What we verified or found | Access / limitation |
|---|---|---|
| [Nemotron-Terminal reproduction on TBLite](https://huggingface.co/datasets/laion/sft-repro-thinking-step630-nemotron-terminal-step1888-openthoughts-tblite-2026-08-13) | Downloaded **100 tasks × 3 attempts**, 300 results and trajectories; 259 verifier rewards, 41 unscored errors | One model only. Good Harbor importer/repeated-attempt pilot; partial rewards and agent timeouts must be preserved |
| [Mixed-RLVR experiment archive](https://huggingface.co/datasets/open-athena/Snowball-67B-A2B-Mixed-RLVR-Experiment-Artifacts) | Downloaded **eight checkpoints at steps 0,2,…,14 × the same 100 task UUIDs** | Genuine temporal sequence, but **skyrl_gym, not Harbor**. Token reward arrays need domain-specific interpretation |
| [Six-arm loop/length sweep](https://huggingface.co/datasets/open-athena/snowball-rlvr-loop-length-sweep-2026-09-29) | Documents repeated evaluation of the same 100 prompts before training and every two steps | Public summaries/configuration found; request raw per-item histories |
| [Broad-domain RLVR campaign](https://huggingface.co/datasets/open-athena/snowball-broad-domain-rlvr-campaign-2026) | Configurations and metrics | Release explicitly excludes raw evaluation-response ZIPs; ask owners for export |
| [2T/5.7T Snowball SFT comparison](https://huggingface.co/datasets/penfever/snowball-5.7t-sft-eval-artifacts), [issue 8225](https://github.com/marin-community/marin/issues/8225) | Two pretraining endpoints × Base/Chat/Thinking/Nemotron-Terminal = **eight stage checkpoints**; 17 conventional benchmarks; downloaded compact table has **12,174 rows** | Full per-item coverage of all cells not established. Retained historical agent traces include an infrastructure-failed job; use canonical selection manifests |
| [Snowball post-SFT eval bundle](https://huggingface.co/datasets/marin-community/grug-67b-a2b-snowball-post-sft-evals) | Broad conventional benchmark and baseline pool; many sample files in inventory | Not fully downloaded/normalized; useful expansion candidate |
| [Marin-8B TB2 traces](https://huggingface.co/datasets/AlienKevin/marin-8b-tb2-eval-traces) | Downloaded **two model conditions × 89 tasks**, ATIF traces | Only 0 and 1 successes; limited signal for savings study |
| [SWE-ZERO traces](https://huggingface.co/datasets/AlienKevin/SWE-ZERO-eval-traces) | Downloaded **1,034 rows, four model conditions, ten splits; 76 tasks common to every split** | mini-SWE-agent; duplicates/missing tasks require reconciliation, not a clean 1,000-trial matrix |
| [Repaired Grug traces](https://huggingface.co/datasets/laion/grug-agentic-s3-step1903-repaired-eval-traces) | Card describes **587 final episodes, 506 scored attempts** | Incomplete diagnostic snapshot; not fully downloaded |
| [Grug agentic v2](https://huggingface.co/datasets/laion/grug-agentic-eval-v2-traces) | Card reports zero examples | No usable bank established |

Additional unaudited leads: `laion/grug-agentic-s3-step1903-agentic-evals-traces`, `DCAgent2/20260727-222003-grug-agentic-s3-step1903-grug-opencode-id-f947-traces`, and AlienKevin Qwen3 SWE-ZERO/ECHO releases. The [Snowball replay index](https://huggingface.co/datasets/open-athena/snowball-replay-index) records training exposure, not evaluation outcomes.

## What to ask collaborators for

Start with a **small tabular export**, not model weights or every trajectory. Thousands of attempt records can fit in a few MB even when full traces are much larger.

Suggested message to Luke, adaptable for other maintainers:

> We're studying whether historical per-task outcomes can reduce the cost of evaluating later checkpoints while retaining statistical guarantees. Could you share the complete outcome tables for your Snowball checkpoint progression and repeated Harbor evaluations? Ideally one row per attempted task, with checkpoint/model ID, task ID and revision, run/attempt ID, score, error status, and evaluation configuration. The SFT steps 172/344/517/1034 plus the starting model would be a great first case. We'd also be interested in your R2E-Gym screening records. Full trajectories aren't necessary initially; a CSV/Parquet export and guidance on retries/timeouts would be enough to assess feasibility.

For every source, request:

- **Model provenance:** checkpoint step, parent model/training run, timestamp, weights revision; distinguish independent recipe runs from one training sequence.
- **Task identity:** stable task/question ID, benchmark and immutable revision, held-out versus training/screening role.
- **Attempt identity and outcomes:** run/trial IDs, repetitions, raw verifier reward, error/timeout category, missing attempts, retry history and canonical selection.
- **Protocol:** harness/agent revision, prompt/template, sampling, token/time budgets, relevant serving settings.
- **Cost, if available:** input/output tokens, duration, monetary or compute cost, so savings can be measured.

Ask whether verifier scores were replaced by exception names in exported traces; this is especially important for the OpenThoughts ablation files. A timeout may still have a verifier reward and need not be an infrastructure failure.

## Local files and evidence boundaries

- `research/notes/openthoughts-data-audit.md`: detailed download audit.
- `experiments/data-audits/results/openthoughts_trials.csv`: compact deduplicated trial records, including source revisions.
- `experiments/data-audits/results/openthoughts_model_task_counts.csv`: model/task counts preserving error categories.
- `experiments/data-audits/results/openthoughts_audit.json`: counts and overlap.
- `experiments/data-audits/results/marin_delphi_gsm8k_flexible.csv`: complete five-model GSM8K matrix.
- `experiments/data-audits/results/marin_harbor_300_trials.csv`: reproduction archive outcome manifest.
- `experiments/data-audits/results/marin_data_audit.json` and `marin_tb2_audit.json`: earlier file-level audits.
- `experiments/data-audits/audit_openthoughts.py`, `download_openthoughts_audit.py`, and `audit_marin_data.py`: audit/download code.
- `research/cache/marin-audit/` and `research/cache/openthoughts-audit/`: Git-ignored raw downloads, manifests, source records.

The older `marin-data-feasibility.md` retains exploratory detail and dated corrections. The larger Delphi archive is present in the ignored cache.

No collaborator has been contacted, no Discord messages were inspected, and no training or paid inference was run. The 11 October replay establishes fixed-bank variance reduction and exposes interval/allocation failures; it does not establish real-world agent cost savings. Future experiments must distinguish stored-bank means from expected performance over new stochastic attempts and retain missingness.
