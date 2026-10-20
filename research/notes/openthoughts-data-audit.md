# OpenThoughts public evaluation audit

Audited 2026-10-08; partial-identification follow-up 2026-10-11. This is a bounded sample, not an exhaustive inventory.

## Verified finding

Downloaded 48 public DCAgent2 dataset repositories (1,545,473,565 bytes of Parquet). Twenty-two were empty. The usable 100K-training ablation subset contains **18 distinct model identifiers, 4,723 unique attempts, and 87 task IDs shared by every model**. Most model/task pairs have three attempts. These are Qwen3-8B training variants (learning rate, optimizer parameters, warmup, weight decay), not a chronological sequence of 18 checkpoints.

Outcomes in that subset:

| Exported result | Unique attempts |
|---|---:|
| Numeric failure, 0.0 | 1,422 |
| Numeric success, 1.0 | 337 |
| AgentTimeoutError | 2,304 |
| SummarizationTimeoutError | 660 |

Only 17 tasks have at least one numeric result for every model. This is **not** a ready-to-use complete binary matrix. Timeout labels may represent policy time limits rather than infrastructure failures. We must establish the intended estimand, grading behavior, and whether the export masks verifier rewards before choosing a treatment. Do not drop timeouts or silently convert them to zero. Shared task names do not verify identical task revisions, serving settings, or harness versions.

## Direct public evidence

- [Example ablation dataset, beta1=0.95](https://huggingface.co/datasets/DCAgent2/eval-laion_100k_beta1_0.95__Qwen3-8B_DCAgent2_terminal_bench_2): 264 unique attempts across 89 tasks; its 2,368 Parquet rows include multiple episodes of the same attempt.
- [Example ablation dataset, beta2=0.998](https://huggingface.co/datasets/DCAgent2/eval-laion_100k_beta2_0.998__Qwen3-8B_DCAgent2_terminal_bench_2): 267 unique attempts, 89 tasks, exactly three attempts/task.
- [GPT-5-nano TB2](https://huggingface.co/datasets/DCAgent2/eval-terminal-bench-2.0-gpt-5-nano-2025-08-07-20260113_145348-traces): the previously advertised 330 records are **258 unique attempts over 86 tasks**, exactly three attempts/task. There are 107 numeric outcomes and 151 AgentTimeoutError labels.
- [Qwen3-8B TBLite](https://huggingface.co/datasets/DCAgent2/eval__openthoughts-tblite__qwen3-8b__lambda-traces): 6,032 episode rows, 567 distinct trials, 99 tasks, two hosted endpoint identifiers. Do not interpret endpoint IDs as two distinct checkpoints. Scores include fractional rewards. This is not yet a verified multi-model TBLite bank.
- [NL2Bash epoch-labelled example](https://huggingface.co/datasets/DCAgent2/dcagent2-terminal-bench-2-penfever-nl2bash-2ep-restore-hp-20251117-143822): six nonempty releases labelled 1, 2, 4, 8, 16, 32 epochs; each has 85–86 tasks and three attempts/task. Downloaded files have conversations and identifiers **but no result or verifier-output column**. Their training lineage and missing scores need separate verification.

## Local artifacts and methodology

- `experiments/data-audits/results/openthoughts_trials.csv`: compact trial records with source repository/revision, model, run, trial, task, raw outcome, numeric score when available, and episode count. Approximately 1.8 MB.
- `experiments/data-audits/results/openthoughts_model_task_counts.csv`: per-model/task counts, preserving timeout categories.
- `experiments/data-audits/results/openthoughts_audit.json`: repository-level counts, outcome histograms, overlap.
- `experiments/data-audits/download_openthoughts_audit.py`: download sample with immutable HF revisions and SHA256 file hashes.
- `experiments/data-audits/audit_openthoughts.py`: offline audit; requires pyarrow. Deduplicates episodes by `(model, run_id, trial_name)` within each repository; checks task identity and conflicting outcomes (none found). It does not merge purported repeated trials across repositories or infer rewards from conversations.
- `research/cache/openthoughts-audit/`: raw public Parquet files, inventory queries, pinned metadata, and manifests. Cache remains Git-ignored.

Inventory searches reached the 1,000-result API limit for Terminal-Bench-related repositories; that is a truncated candidate listing, not a count of models. The inspected sample intentionally includes epoch-labelled releases and the public `eval-laion_100k_` ablation series. It is not random and cannot estimate prevalence of empty or unusable uploads in the full collection.

## Assessment for the project

Public historical per-task data exists and is downloadable without contacting the authors. The ablation series is a concrete cross-model pilot candidate. Before a statistical savings experiment, resolve timeout scoring and benchmark/harness revision compatibility. For within-run checkpoint reuse, the epoch-labelled NL2Bash series is promising but lacks exported scores; Luke's documented Snowball sequence remains another candidate. An outcome export from the OpenThoughts evaluation database could resolve gaps without transferring trajectories.

## Partial-identification follow-up, 11 October

The offline [candidate audit](../../experiments/historical-replay/audit_cached_candidates.py) computes equal-task averages over the 87 shared task names, retaining each task's recorded attempts. Numeric labels contribute their exported values; each unscored attempt remains unknown in `[0,1]`. This gives honest lower/upper bounds without silently dropping timeouts or assigning them zero.

Across 18 models the intervals are **52.9–71.3 percentage points wide**, and every pair overlaps. For example, `100k_lr1e-6` is bounded approximately **[4.21%,75.48%]**; the observed numeric-only attempt mean is a different, selected-data target. [Per-model bounds, outcome categories, and source hash](../../experiments/historical-replay/results/openthoughts_partial_identification.json).

These bounds quantify unresolved scoring semantics, not sampling uncertainty, and a named timeout may legitimately be zero under an explicit benchmark policy. Task-name overlap still does not verify revision identity. The completed [SWE-bench/Marin replay](../../experiments/historical-replay/report.md) therefore uses reconciled binary banks rather than this unresolved table. No paid experiments or new large trace downloads were needed.
