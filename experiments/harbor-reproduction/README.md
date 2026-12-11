# Reproducing the GPQA stopping comparison

From the repository root, `uv run --locked python experiments/harbor-reproduction/replay.py` runs the November 18 stopping-curve comparison for the first Nemotron 3.5 Super VL run. The [root README](../../README.md) gives setup and expected output.

## Inputs

The [history matrix](../../data/harbor-history.csv) combines the October 22–23 base runs on GPQA Diamond (198 tasks), Aider Polyglot (225), Terminal-Bench 2.1 (89), and SkillsBench (87). Identify a task by **both** benchmark and task ID. Model columns contain rewards from 0 to 1, including partial credit on SkillsBench. The base evaluation counted unscored tasks as zero. Two dated GPQA columns contain earlier MiniMax and gpt-oss runs available before the Nemotron evaluation. Empty cells outside GPQA mean the prior run was unavailable for that benchmark.

The [outcome CSV](../../data/nemotron-gpqa-run1.csv) contains the held-out Nemotron run. Its outcomes drive the simulated observations and supply the full score used to check coverage. The history excludes this run. The [source manifest](sources.json) records the original CSV hashes and the replay settings.

## Replay

The [driver](replay.py) uses the study's [estimators](../single-run-history-estimator/). It preserves GPQA row order and the original NumPy seed sequence (20261118, run index 5). The two random-order methods share permutations. The adaptive method draws batches of eight with a 30% uniform component after warm-up. The first eligible checkpoint is 16 tasks. When a replay reaches all 198 without meeting the width target, its stop is 198 and its final score is exact.

## Live verification

The [root README](../../README.md) uses the general VM evaluation command with GPQA Diamond and the study's gpt-oss-20b model. The evaluator uses the six base columns and the earlier MiniMax column, matching the history available for the first gpt-oss run. Seed 34 selects physics task 0 for this single-task check. A fresh model response can differ from earlier runs.

**December 10, 2026 (Pacific).** On a fresh GCE VM, gpt-oss-20b earned reward 1 with zero exceptions. The trial took 66 seconds and Harbor reported $0.000209 in model usage, excluding VM charges. [Recorded result](gpt-oss-gpqa-vm.json). The [earlier local Docker check](2026-12-10-local-check.json) used a different model.
