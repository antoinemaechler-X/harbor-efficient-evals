# Experiments

## Harbor reproduction · December 10, 2026

Can a fresh checkout reproduce the first Nemotron GPQA stopping comparison? The 300-replay check recovered 74.0, 85.3 and 101.9 mean tasks for adaptive with history, random with history, and plain random sampling. A fresh gpt-oss-20b trial on GPQA task 0 passed on a GCE VM using seven history columns (seed 34). [Protocol, configuration and results](harbor-reproduction/README.md).

[Nemotron–Polyglot repeat, December 10](nemotron-polyglot-repeat/README.md): fresh full-bank evaluation against the original six-model history; launched on GCE.

## October archive

Saved state as of **2026-10-12 (Pacific)**; cloud rows retain their dated October 9 snapshots.

For the **19 October collaborator handoff**, start with the repository's
[offline quick start and code map](../README.md). Code, normalized outcome tables,
compact results, figures, and the PDF report are included; raw trajectories,
download caches, and copied runtime sources are not. No new experiment was run
to prepare this handoff.

Proposal planning on 9 October now prioritizes historical-data-assisted task
selection in Harbor; see the [revised research scope](../research/notes/research-brief.md).
The [LaTeX proposal](../research/proposal/cs329z-proposal.tex) centers FAQ, with
other selection methods as alternatives and EarlyEval as longer-term work.
The integration targets practical Harbor usage; a generic method platform is
not a project deliverable.
The primary planned evaluation target is Terminal-Bench 4.0; TB-Science and
other Harbor agent benchmarks are candidates for additional evaluation.
Applications are checkpoint tracking and regression detection.
The October 11 exploration adds public-label replays, mathematical checks, and
an offline Harbor prototype. Their variance/error improvements are not measured
live evaluation savings. No paid model calls or cloud jobs were launched.
[Initial exploration verification](../research/sources/exploration-verification-2026-10-11.json):
54 passing unit tests, exact mathematical checks, reproduced pilot tables,
actual-source Harbor schema/planner checks, and validated result provenance.

| Experiment | Question / setup | Saved status and evidence |
|---|---|---|
| [Statistical audits](statistical-audits/README.md) | Can randomized continuation estimate a fixed bank's score? Includes a separate FAQ oracle check. | Synthetic calculations and five mathematical tests; no measured agent savings. |
| [Public data audits](data-audits/README.md) | Which public outcome/trace banks support retrospective evaluation? | Full SWE-bench audited separately below; R2E-Gym and Nebius remain agentic leads. QA archive inventory is background. [Data assessment](../research/notes/evaluation-data-sources.md). |
| [Historical outcome replay](historical-replay/README.md) | Frozen historical correction and allocation on 11×500 SWE and 5×1,319 Marin matrices; provider holdouts, paired replay and exact interval enumeration. | Complete Oct 11: variance gains and shift failures; joint exact intervals give modest width gains on 8/11 SWE targets. [Report](historical-replay/report.md). |
| [Repeated-outcome replay](repeated-outcome-replay/README.md) | Separate task and attempt sampling on 17×1,319×128 recorded Marin outcomes; exact two-stage variances. | Complete Oct 11: attempt noise limits one-attempt historical correction; equal-budget tradeoffs. [Report](repeated-outcome-replay/report.md). |
| [Batched FAQ replay](batched-faq-replay/README.md) | NumPy FAQ adaptation; held-out SWE models, batch sizes 1/5/20/100, rank and governor ablations. | Complete Oct 11: frozen correction gains; adaptive policy is rank-sensitive and intervals approximate. [Results](batched-faq-replay/results/). |
| [Full SWE-bench replay](swe-full-replay/README.md) | 2,294 tasks × 17 accepted agent submissions, primary single-attempt cohort 15; matched 500-task subbanks, earlier-submission sensitivity, rank-2 FAQ on five targets with 14 historical conditions each. | Complete Oct 11: at 400 draws FAQ RMSE 1.392 pp vs uniform 2.372; batch 20 comparable. Similar FAQ on 500 tasks does not support task count alone as earlier bottleneck. [Results](swe-full-replay/results/), [verification](../research/sources/swe-full-replay-2026-10-11.json). |
| [Batch-ten and cold-start study](swe-full-replay/README.md#batch-ten-study-and-report) | Same five full-SWE targets and fourteen histories; budgets 20/50/100/200/400, eight policies, 200 paired repetitions; warmup and prior-covariance sensitivities. | Complete Oct 11 / Oct 12 UTC: batch ten matches sequential accuracy, initialization variants do not justify a new default, low-budget normal coverage fails. Finite-sample bound proved but wide. [Report](../output/pdf/batch-faq-agentic-evaluation-report.pdf), [results](swe-full-replay/results/2026-10-12-batch10-study/). |
| [Matched SWE PPI comparison](swe-ppi-comparison/README.md) | Same frozen five targets, histories, budgets and 200 paired draws; six new scalar-correction variants plus four saved controls. | Complete Oct 12: simple PPI-style RMSE 6.997 pp vs batch FAQ 8.371 at 20 draws; at 400, 1.659 vs 1.359. Additional slope fitting adds little. Nine tests; no paid calls. [Results](swe-ppi-comparison/results/2026-10-12-matched/aggregate.csv). |
| [Official DeepSWE outcome bank](deepswe-public-replay/README.md) | Can Muse Wonder's benchmarks supply historical labels? Public v1.1 table: 31,617 trials, 70 configurations, 28 model names, 113 tasks. | Audit complete Oct 12; 37 complete four-attempt configurations spanning 22 models, all 70 aggregate scores reproduced. No Wonder column in Sept 22 snapshot; no FAQ replay yet. [Matrices and audit](deepswe-public-replay/results/2026-10-12-audit/). |
| [Public Harbor DeepSWE jobs](harbor-public-deepswe/README.md) | Outcome/status/runtime export for 113 tasks × three scaffolds × three repeats of Astra xhigh. | Audit complete Oct 12: 1,017 trials, one unscored verifier timeout, mixed Codex versions. Mean recorded lifecycle 13.1–15.6 min; no new execution. [Evidence](harbor-public-deepswe/results/2026-10-12/). |
| [ProgramBench public heatmap](programbench-public-audit/README.md) | Published 200-task × 25-condition partial scores and >=95%-tests endpoint. | Extracted Oct 12: 4,980 observed cells, 20 missing; 12 complete columns. Submission/attempt/version audit still needed; no Wonder column or FAQ replay. [Evidence](programbench-public-audit/results/2026-10-12/). |
| [FAQ/PPI mathematical audit](faq-math-audit/README.md) | Exact batching/variance, rare residuals, power tuning, finite-bank cross-fitting; real-label two-stage pilot. | Complete Oct 11: identities/counterexamples and negative calibration-pilot comparison. [Derivations](../research/notes/faq-oracle-check.md). |
| [Small-bank planning](small-bank-planning/README.md) | Exact 89/100-item interval planning, stochastic-attempt variance, completion-order bias. | Complete Oct 11; analytic/enumerated, no benchmark-performance claim. [Tables](small-bank-planning/results/2026-10-11/). |
| [Harbor selection prototype](harbor-selection-prototype/README.md) | Immutable plans, pinned JSON adapter, actual-source schemas and local JobPlan construction. | Complete offline Oct 11: 22 tests; native provenance mismatch documented; executor untested, no public PR. [Adapter](harbor-selection-prototype/ADAPTER.md). |
| [TB2 pilot](harbor-pilot/README.md) | Qwen3-Coder + Terminus-2 on 10 selected tasks, local Docker. | Complete: 2/10 native passes; [summary](harbor-pilot/summary-10.json). |
| [TB4 local pilot](harbor-tb4/README.md) | Qwen3-Coder on 10 selected TB4 tasks. | Interrupted; [separate summary](harbor-tb4/local-interrupted-summary.json). |
| [TB4 cloud Qwen](harbor-tb4/cloud/README.md) | Same TB4 selection on native x86 Google Cloud. | Complete: 0/10; [results](harbor-tb4/cloud-results.md). |
| [TB4 cloud Luna](harbor-tb4/cloud/luna/README.md) | Luna + Codex on the same 10 tasks. | Complete: 0/10, including two integration failures; [results](harbor-tb4/luna-cloud-results.md). |
| [TB4 Luna repeats](harbor-tb4/cloud/luna-repeat/README.md) | Corrected provider config; 5 easier tasks + 15 repeat attempts. | Complete Oct 9: easy 3/5, repeats 5/15, no final Harbor exceptions. $8.20324 model cost; traces verified and credential-redacted. [Results](harbor-tb4/luna-repeat-cloud-results.md). |

## Where things live

For future authorized runs, the user's **9 October** scheduling decision is to fill a shared queue across groups instead of waiting at batch boundaries. It did not alter the now-completed Luna run. [Scheduling note](harbor-tb4/cloud/luna-repeat/README.md#scheduling-follow-up).

Each offline experiment has scripts and compact `results/` tables together.
The Harbor directories keep their existing paths because viewers, deployed
jobs, and trace collectors use them.

Within Harbor experiments, `configs/` and batch/job JSON describe the protocol;
`run*.py` launch work, `status.py` reads local state, and `summarize.py` derives
summaries. `cloud/` contains deployment records, watchdogs, and trace retrieval
scripts. Its `luna/` and `luna-repeat/` folders are distinct runs, not duplicates.

Raw traces are local and ignored:

- `harbor-pilot/results/jobs/`: TB2 runs.
- `harbor-tb4/results/jobs/`: interrupted local TB4 runs.
- `harbor-tb4/results/cloud/`: cloud Qwen.
- `harbor-tb4/results/luna-cloud/`: first Luna run.
- `harbor-tb4/results/luna-repeat-cloud/`: corrected Luna run.

`harbor-tb4/audit-2026-10-09/` is a frozen investigation: `report.md` explains
findings; `official/`, `prior/`, `live/`, and `integration/` hold supporting
evidence. Copied runtime source and raw official trajectories are ignored.
Keep this snapshot separate from later run results.
