# Full SWE-bench agentic replay

Source audit and replay completed **11 October 2026 Pacific / 12 October UTC**.
This directory uses recorded public agent submissions, not newly run agents.
[Results and interpretation](../../research/notes/experiments-and-data.md#full-swe-bench-agentic-replay-11-october):
historical correction helps; matched 500/2,294-task FAQ comparisons do not support
task count alone as the earlier bottleneck. Batch 20 is competitive with sequential
feedback in this exploratory rank-2 replay.

The requested [nine-page report](../../output/pdf/batch-faq-agentic-evaluation-report.pdf)
adds ten-task batches, initialization checks, mathematical guarantees, paper-style
figures and a frozen evaluation protocol. See [the completed follow-up](#batch-ten-study-and-report).

## Audited sources and outcome definitions

Pinned [official submission inventory](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/test):
24 directories, comprising six excluded RAG baselines and **18 agentic
submissions**. **17** pass the full-bank denominator, unique resolved-ID,
per-repository aggregate, and canonical-ID checks. The older Claude-3-Opus
SWE-agent report is excluded: its aggregate denominator is 2,085 and its 241
resolved entries contain only 213 unique IDs.

The **2,294 task IDs** independently match the official
[SWE-bench test dataset](https://huggingface.co/datasets/princeton-nlp/SWE-bench/tree/e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6),
revision `e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6`. Compact submission inventories,
README/metadata and result tables total **1,909,415 bytes**. The independent ID
anchor required a **12,097,227-byte** test Parquet download; only its ID column
was extracted. Total source data: **14,006,642 bytes**. No trajectories, patches,
agent logs, inference calls, paid APIs, or cloud jobs were downloaded/launched.
Parquet extraction used temporary isolated DuckDB 1.4.3; project dependencies
were unchanged. Raw files remain in ignored `research/cache/swe-full-audit/`.

The primary outcome is the **recorded full-denominator submission-resolution
indicator**: 1 for a resolved task and 0 otherwise. This treatment has an
explicit official contract, rather than an assumption that absence means a
graded failure: the pinned [scoring source](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/analysis/get_results.py)
iterates every task, records missing generation/logs separately, and divides
resolved count by the entire split. Every accepted report's per-repository
denominators and unique resolved counts agree. This endpoint includes missing
submissions and integration failures as unsuccessful submissions; it is not an
estimate of success conditional on a normally completed attempt.

| Cohort | Conditions | Recorded-score tasks | Common tasks after observable-status restriction |
|---|---:|---:|---:|
| All accepted submissions | 17 | 2,294 | 1,364 |
| Declared single attempt | **15** | **2,294** | **1,372** |
| SWE-agent family | 4 | 2,294 | 1,777 |
| Amazon Q, declared single attempt | 3 | 2,294 | 2,185 |

These are **model/system submission conditions**, including different model
releases and scaffold versions. They are not a genuine training-checkpoint
series. Four SWE-agent conditions provide a closer family comparison, but the
last uses SWE-agent 1.0 and different tools. The Amazon Q conditions are dated
service-development releases with undisclosed models. Multiple conditions do
not imply that every column represents a distinct base model.

Important preserved flags:

- Amazon Q May 2025 and Salesforce SAGE metadata declare `attempts: 2+`, despite
  README pass@1 claims. They remain in the broad matrix but are excluded from
  the declared-single-attempt cohort.
- June 2024 SWE-agent Sonnet metadata names an October 2024 model revision.
  It remains in cross-sectional comparisons but is explicitly excluded from
  chronological targets and histories. Dates are submission-directory dates,
  not verified execution times or training steps.
- Factory and Honeycomb carry official metadata warnings. The optional
  13-condition cohort excludes these as well as the multi-attempt submissions.
- The strict sensitivity excludes explicit missing generation/logs, install or
  reset failures, test errors/timeouts, unapplied patches, and legacy unlisted
  or unclassified items. Compact reports do not expose every error cause, so
  this is an **observable-status restriction**, not a certified failure-free
  completed-attempt bank. Different intersections target different task banks.

## Files and reproduction

- [outcomes.csv](results/outcomes.csv): `task_id` then 17 condition columns;
  complete recorded submission-score bank.
- [observed_outcomes.csv](results/observed_outcomes.csv): same shape with explicit
  `NaN` for restricted/unknown cases; no missing-to-zero conversion here.
- [statuses.csv](results/statuses.csv): source categories retained separately;
  categories may overlap and should not be summed as disjoint counts.
- [conditions.json](results/conditions.json): model/scaffold/date/attempt fields,
  source paths, completeness, warnings and aggregate checks.
- [cohorts.json](results/cohorts.json): cohort names to condition-name lists;
  [cohort_audit.json](results/cohort_audit.json) adds common observed task IDs.
- [chronology_exclusions.json](results/chronology_exclusions.json): condition to
  exclusion reason; apply to historical and target conditions alike.
- [audit.json](results/audit.json), [canonical provenance](results/canonical_provenance.json)
  and [source manifest](results/source_manifest.json): immutable revisions,
  byte counts, Git blob hashes, SHA-256 hashes, exclusions and output hashes.

The audit runner uses only the Python standard library. Cached reproduction
refuses to overwrite existing results; supply a fresh **absolute** directory:

```bash
python3 experiments/swe-full-replay/download_audit.py --offline \
  --canonical-ids research/cache/swe-full-audit/canonical_task_ids.json \
  --output "$PWD/experiments/swe-full-replay/results-NEW"
python3 -m unittest discover -s experiments/swe-full-replay -p 'test_download_audit.py'
```

Without `--offline`, the runner fetches only the pinned compact report sources.
The independent canonical-ID extraction is recorded in its provenance file and
is not repeated by this runner. Three source-audit tests check missing/error
handling, preservation of metadata contradictions, and pinned-cache integrity.

## Completed replay

- [Full submission-score results](results/2026-10-11-submission-score/summary.json):
  15 target conditions, four-condition SWE-agent and three-release Amazon
  sensitivities; 20 random 500-task subbanks, exact SRS variances, and normal
  interval diagnostics (1,000 repetitions). FAQ uses the five latest eligible
  targets, 14 historical conditions each, rank 2, 100/400 draws and 200 paired
  randomizations. Only the first random subbank is used for FAQ.
- [Observed-status sensitivity](results/2026-10-11-observed-intersection/summary.json):
  frozen correction only; 500 normal-diagnostic repetitions. Its task intersection
  depends retrospectively on all cohort conditions, including future submissions.
  Earlier-only prediction here is not a prospective deployment validation.
- Each directory includes its configuration, input/output hashes and population
  identity. Both initial computations saved all tables, then failed at the final
  manifest writer's relative-path conversion. Missing manifests were recovered
  after checking complete output counts and executed-source hashes; no measurement
  tables were overwritten. The writer is fixed and a relative-path smoke run passes.

Replay requires Python and NumPy (tested 3.12.14 / 2.3.5). Use fresh output paths:

```bash
python3 -m unittest discover -s experiments/swe-full-replay -p 'test_*.py'
python3 experiments/swe-full-replay/run_replay.py \
  --cohorts experiments/swe-full-replay/results/replay_cohorts.json \
  --chronology-exclusions experiments/swe-full-replay/results/chronology_exclusions.json \
  --faq-cohorts declared_single_attempt --output /tmp/swe-full-NEW
python3 experiments/swe-full-replay/summarize.py /tmp/swe-full-NEW
```

For the strict sensitivity, add `--outcomes experiments/swe-full-replay/results/observed_outcomes.csv
--endpoint observed_intersection --skip-faq --repetitions 500`, with another fresh
output directory. Seeds, fixed rank, fit settings and scheduling implementation
are preserved in the runner and imported [FAQ adaptation](../batched-faq-replay/README.md).

## Batch-ten study and report

Completed **11 October Pacific / 12 October UTC**, offline only. Same five target
conditions, same fourteen histories each, same rank/fitting settings and original
100/400-budget random seeds. Grid: 20/50/100/200/400 draws, eight policies, 200
paired repetitions. Uniform warmup consumes ten of those draws; covariance scale
four is a declared sensitivity, not a tuned winning initialization.

- [Results and planned manifest](results/2026-10-12-batch10-study/): 25 compact
  replicate NPZs, 200 metric rows, 600 paired comparisons, per-target checkpoints,
  exact input/output hashes and 100.6 seconds recorded local runtime.
- [Report](../../output/pdf/batch-faq-agentic-evaluation-report.pdf),
  [PNG/SVG figures and plotted numbers](figures/2026-10-12-batch10/),
  [paper plotting audit](PAPER_PLOT_PROTOCOL.md),
  [mathematical contract](../../research/notes/faq-oracle-check.md#9-ten-concurrent-tasks-estimator-honest-bounds-and-delayed-feedback).
- [Runner](batch10_study.py), [figure builder](build_figures.py),
  [PDF builder](build_report.py). Eleven added tests cover exact tiny-bank
  identities, short batches, cold-start accounting, old-policy equivalence,
  fixed-lambda bounds and manifests. All fifty checked original 100/400 control rows
  reproduce within floating-point precision. Rolling asynchronous execution is
  a separately specified design, not implemented by this barrier replay.

Use fresh output directories. The replay needs NumPy; figure/PDF construction
additionally needs Matplotlib, ReportLab and Pillow:

```bash
python3 experiments/swe-full-replay/batch10_study.py --output /tmp/batch10-NEW
python3 experiments/swe-full-replay/build_figures.py --input /tmp/batch10-NEW --output /tmp/batch10-figures-NEW
python3 experiments/swe-full-replay/build_report.py --input /tmp/batch10-NEW --figures /tmp/batch10-figures-NEW --output /tmp/batch10-report-NEW.pdf
```

For this local build only, plotting dependencies were isolated in ignored
`research/cache/report-python`; the statistical replay kept its existing
Python 3.12.14 / NumPy 2.3.5 runtime. The [source and verification record](../../research/sources/batch10-study-2026-10-12.json)
tracks the separate rendering environment. The visible five-target suite is
exploratory; consistent reuse is regression checking, not a fresh confirmatory test.
