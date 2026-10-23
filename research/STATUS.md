# Research status

Updated **2026-10-23 (Pacific)**, from saved repository evidence. This page is not a live
cloud monitor. The [experiment index](../experiments/README.md) links each run.

**19 October collaborator handoff:** code, normalized outcome tables, compact
replay results, figures, and the report are prepared for sharing in this repository.
See the [onboarding and offline quick start](../README.md). This packaging update
does not add experimental results or refresh the saved cloud status; raw traces,
caches, task archives, and copied runtime sources remain local and ignored.

## What we know

- **23 October:** SkillsBench (87 tasks, built-in time limits, partial
  credit), same six models and rules: Haiku 0.418, DeepSeek 0.385, GLM 0.373,
  MiMo 0.334, Luna 0.302, Qwen 0.300. Unlike the other three benchmarks, the
  open models often hit the time limit while working (Qwen on 53 tasks), so
  this one partly measures speed. Three tasks cannot run with any agent and
  count as 0 for everyone; the oracle passes 71 of 87, and on those 71 the order
  is unchanged. SkillsBench cost $15.30 on the lab key, which has now used
  $65.04 in total ($134.96 left).
  [Results and caveats](../base-benchmark/README.md#results-2026-10-22-to-2026-10-23).
- **22 October:** new task × model matrices from our own cloud runs, one pass
  per model per task with unscored tasks counted as 0. Terminal-Bench 2.1 (89
  tasks, 4x agent limit): Qwen3.8 Flash and GLM 5.3 Flash 0.809, DeepSeek V4.1
  Flash 0.787, Claude Haiku 5.5 (Claude Code) 0.764, MiMo V2.6 Flash 0.753,
  GPT-6 Luna (Codex) 0.506. Aider Polyglot (225 tasks, 45 min limit): Qwen
  0.867, GLM 0.853, DeepSeek 0.667, Haiku 0.627, MiMo 0.511, Luna 0.476. GPQA Diamond (198, 60 min): Qwen 0.914, DeepSeek 0.894, GLM 0.869,
  Luna 0.854, Haiku 0.823, MiMo 0.717 (possible training exposure; setup
  failures rerun once). GLM's column merges a broken first run with
  reruns of only its failures, and Polyglot's C++ tasks partly test recall of
  hidden API names. OpenRouter spend so far is about $66 ($42.85 on the lab key
  as of 22 October evening, about $23.57 earlier on a personal key); Haiku and Luna ran on subscriptions. [Results and caveats](../base-benchmark/README.md#results-2026-10-22-to-2026-10-23).
- **12 October follow-up:** the replay implements FAQ's factor model, online
  posterior updates, hybrid sampling and importance correction; batch ten delays
  feedback. It is an algorithm adaptation with declared settings and numerical
  safeguards, not a reproduction of the paper's tuned experiments. The older
  Harbor prototype only implements the frozen correction contract.
  [Exact fidelity audit](notes/faq-oracle-check.md#10-what-the-implementation-retains-from-faq-and-how-ppi-fits).
- A matched **PPI-style comparison** is complete on the same frozen full-SWE
  suite. Simple historical correction gives mean target RMSE **6.997 pp at 20
  draws**, versus batch FAQ **8.371**; at 400, **1.659 vs 1.359**. Extra scalar
  coefficient tuning/cross-fitting adds little here. Normal intervals remain
  approximate; crossfit is a custom scalar adaptation. Nine tests pass, with
  saved FAQ controls reproduced numerically and no new model calls.
  [Results and interpretation](notes/experiments-and-data.md#matched-ppi-comparison-12-october-2026).
- Muse Wonder's **12 October release** supplies promising benchmark directions.
  Official DeepSWE v1.1 outcomes are now downloaded and audited: **31,617 trials,
  70 configurations, 28 model names, 113 tasks**; **37** configurations have four
  scored attempts everywhere. The snapshot predates Wonder and contains no
  Wonder outcomes. This strengthens historical diversity, not task count.
  ProgramBench exposes 25×200 partial scores with 20 missing cells; its protocol
  audit is incomplete. Harbor supports DeepSWE, TB4, SWE-Marathon and a
  ProgramBench port, while similarly named Finance/Harvey/OSWorld ports must
  not be equated to the release's versions. [Benchmark inventory](notes/evaluation-data-sources.md),
  [DeepSWE audit](../experiments/deepswe-public-replay/README.md),
  [Harbor inventory](sources/muse-harbor-inventory-2026-10-12.json).
- The user revised the proposal direction on **9 October**: a Harbor option
  for cheaper repeated evaluation using historical outcomes, centered on FAQ
  as the core method, with other task-selection options and early stopping
  reserved for longer-term work.
  The main contribution is a concrete FAQ integration and upstream PR, laying
  foundations for efficient evaluation in production workflows. Planned applications are checkpoint tracking and regression detection on
  Terminal-Bench 4.0, with TB-Science and other Harbor benchmarks as candidates;
  empirical savings remain unproven. [Scope](notes/research-brief.md).
- Offline real-label replay now exists: **11 models × 500 SWE-bench tasks**
  and **five Marin Delphi arms × 1,319 GSM8K questions**. At 100 sampled tasks,
  frozen historical correction has median exact variance ratios **0.350** and
  **0.182** relative to uniform sampling; SWE provider-held-out ratio **0.363**.
  These are conditional results on saved outcomes, not measured live savings.
  Two conflicting/incomplete SWE submissions were excluded by source checks.
  [Audited data and replay](../experiments/historical-replay/report.md).
- Repeated attempts materially change that benefit. Across 17 cached Marin
  model conditions, selecting one of 128 recorded attempts per sampled task
  makes within-task noise **92.3%** of total variance at 100 tasks. Historical
  correction then reduces variance by about **5%**, versus **68%** using all
  128 attempts per sampled task. This targets the fixed recorded attempt bank;
  cross-model alignment is inferred and scores are formatting-sensitive.
  [Exact decomposition](../experiments/repeated-outcome-replay/report.md).
- Historical certainty can fail under shift: unguarded Neyman allocation has
  **3.06×** uniform variance on one SWE target. Normal intervals can miss rare
  residuals badly, even at 80% sampling. Exact joint two-stratum inference gives
  a smaller improvement: mean expected full width **15.435 vs 16.281 points**
  for uniform at 100 SWE tasks, narrower on 8/11 targets. All 63,001 possible
  stratum success-count pairs pass the 95% coverage audit. This is a fixed-budget
  interval gain, not measured cost-to-precision savings or universal dominance.
  [Negative results](../experiments/historical-replay/report.md#intervals-lower-variance-does-not-guarantee-confidence).
- A NumPy FAQ adaptation now tests sequential, frozen, and batched policies on
  the audited SWE bank, with separate schedule/feedback ablations. A simple
  frozen prediction baseline is competitive; increasing factor rank from 2 to 4
  makes the sequential adaptation worse than uniform here. Settings are
  exploratory, not the paper's tuned reproduction. An honest calibration pilot also failed
  to improve average error; recycling its information avoids a known splitting
  penalty. [FAQ replay](../experiments/batched-faq-replay/README.md),
  [pilot results and derivations](notes/faq-oracle-check.md).
- The larger **agentic** follow-up is complete: full SWE-bench provides **2,294
  tasks × 17 accepted submissions**, with 15 declared-single-attempt conditions
  used for the primary replay. These are model/scaffold releases, not training
  checkpoints. At 100 distinct tasks, historical correction has mean exact RMSE
  **2.937 vs 4.010 points** for uniform. Actual rank-2 FAQ on five held-out targets
  at 400 draws gives **1.392 points**, versus **2.372** uniform and **1.696** frozen
  prediction; batch 20 gives **1.380**. Restricting the same history/factors to
  500 tasks gives sequential FAQ **1.399**, so task count alone is not supported
  as the earlier bottleneck. Approximate intervals, heterogeneous protocols,
  fixed saved outcomes and official missing/error scoring limit interpretation.
  No paid runs. [Completed experiment](../experiments/swe-full-replay/README.md),
  [results and size comparison](notes/experiments-and-data.md#full-swe-bench-agentic-replay-11-october).
- Small-bank inference needs an explicit target. For a fixed 89-item binary
  bank, the standard exact 95% interval needs 75 uniform draws for full width
  at most 10 points in every observed case. Fresh-attempt uncertainty remains
  at a task census. Exact checks also verify batching identities, cross-PPI
  adaptation pitfalls, and unbiased increment-variance estimation; none is a
  new without-replacement claim. [Statistical design](notes/statistical-design.md).
- The **batch-ten and initialization follow-up** is complete on the same five
  full-SWE targets and fourteen histories: five budgets, eight methods and 200
  paired randomizations. At 400 draws, mean target RMSE is **1.359 pp** for batch
  ten, **1.392** sequential and **2.372** uniform. Uniform warmup has no convincing
  aggregate gain; fourfold prior covariance harms low-budget performance.
  At 20 draws, batch-ten Eq. 9 coverage is only **76.7%**, despite apparent width
  efficiency **4.28**. A proved finite-sample bound remains nearly vacuous
  (mean width **97.8 pp** at 400 draws). The statistical batching contract passes
  exact tiny-bank checks; rolling ten-worker Harbor execution remains untested.
  [Nine-page report](../output/pdf/batch-faq-agentic-evaluation-report.pdf),
  [reproducible study](../experiments/swe-full-replay/README.md#batch-ten-study-and-report).
- A tested offline Harbor **plan → dispatch → observe → report** prototype and
  pinned JSON adapter exist (22 tests). The narrow upstream seam is resolved
  `JobPlan`/`TrialLock` selection before queue submission. Actual pinned-source
  schemas and local plan construction pass offline checks. The native export
  correctly fails the strict adapter's provenance check because installed
  distribution metadata lacks the source commit. Executor integration remains
  untested; the feature is not installed in Harbor and no public PR was opened.
  [Prototype and integration plan](notes/harbor-integration.md).
- The TB2 Qwen pilot finished at 2/10. Cloud TB4 Qwen finished at 0/10; the first
  Luna run also returned 0/10, with two integration failures. These are selected
  diagnostic tasks, not estimates of overall benchmark performance.
- The corrected Luna run completed on **Oct 9**: easier tasks **3/5**, repeats
  **5/15** (React 1/5, risk 4/5, archive 0/5), with 12 graded zeros and no final
  Harbor exceptions. Model spend was $8.20324 for this run, $10.95123 cumulative
  TB4. All 509 outputs were downloaded and hash-verified; three credential-bearing
  trace files were redacted locally. VM confirmed TERMINATED, disk preserved,
  monitor paused. Rotate the exposed OpenRouter key. Native
  rewards retain the independent audit's integration/specification caveats.
  [Final results](../experiments/harbor-tb4/luna-repeat-cloud-results.md);
  [frozen earlier audit](../experiments/harbor-tb4/audit-2026-10-09/report.md).
- OpenThoughts remains blocked for score comparison by unscored outcomes:
  honest missing-label bounds span 53–71 percentage points on the 87-task
  overlap. Marin's 17 pass@128 GSM8K columns support the repeated-outcome
  analysis above, but prompt hashes and a dense same-run Harbor checkpoint
  history remain unverified.
  [Data assessment](notes/evaluation-data-sources.md).

## Next questions

The **9 October 2026** scheduling preference remains a shared queue for future
authorized runs, retaining native timeouts/resource limits. A frozen statistical
plan is compatible with that queue; inference must account for its entire cohort,
including slow/pending outcomes. The October 11 work launched no paid model or
cloud jobs. [Scheduling note](../experiments/harbor-tb4/cloud/luna-repeat/README.md#scheduling-follow-up).

1. Rotate the exposed OpenRouter credential; preserve the sanitized local traces
   and original remote disk. Diagnose remaining graded failures using existing
   artifacts before considering any separately authorized reruns.
2. Use the audited public banks for offline implementation comparisons; request
   Luke's chronological Harbor outcomes for the actual later-checkpoint use case.
   Verify revisions, attempt identity, and timeout scoring before pooling.
   **User clarification, 11 October:** the larger-bank comparison must remain
   agentic. The full SWE-bench source audit and matched 500/2,294-task replay are
   now complete. Next isolate historical-model count and predictor fit from
   protocol/target differences; do not attribute the earlier result to task count
   alone. The documented 2,299-task R2E-Gym screening through Marin still needs an
   outcome export and training-selection caveats.
   Nebius's released agent trajectories and 32,079-task SWE-rebench-V2 are
   additional leads, with different outcome-availability limitations.
   The **12 October DeepSWE bank** is now a stronger immediate replay candidate:
   predeclare model-group holdouts (all reasoning settings of a target model),
   budget grid and repeated-attempt endpoint. Keep the existing SWE suite as a
   fixed comparison, and reserve a genuinely new release rather than tuning on
   all available columns. ProgramBench needs submission/version/missingness
   validation first. No new FAQ results on either bank are claimed yet.
   Cross task count with historical model count; the earlier SWE adaptation had
   only ten historical models. FAQ's large QA banks are background only, not the
   requested next experiment. [Agentic candidates](notes/evaluation-data-sources.md#larger-agentic-banks-scope-clarification-11-october).
3. Keep the new batch-ten regression suite fixed. Validate any initializer or
   small-budget fallback rule on historical pseudo-targets before testing a new
   reserved release; the five current targets have already been inspected.
   Prioritize uncertainty that remains useful with rare residuals, and compare
   task-count, actual historical cost, and interval width separately. Simple
   corrected uniform sampling is now a required strong baseline. Separate
   task-selection variance from repeated-attempt variance before forecasting
   benefits for new agent runs. The exact two-stratum construction is a useful
   finite-bank comparator; adaptive/stopped-time validity remains separate.
4. Resolve the runtime provenance/packaging contract exposed by the actual-source
   adapter checks and validate a no-model mock/oracle executor; then prepare a small human-owned upstream
   design discussion. FAQ remains the core method, with its predictor and
   statistical report separated from ordinary selected-task means.

Recorded credit balances and budgets are historical observations. Recheck them
before planning new paid work; see each cloud run's config for its own budget.
