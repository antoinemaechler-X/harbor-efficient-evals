# Efficient agent evaluation with Harbor

Estimate a model's full benchmark score from a sample of tasks. The evaluator uses earlier models' outcomes to predict task difficulty, selects tasks in batches, and updates the score estimate after Harbor grades each batch.

## Run an evaluation on a VM

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install). Run `gcloud auth login` with an account that can create VMs and connect over SSH. Use a billing-enabled project with the Compute Engine API enabled. From the repository root, copy `.env.example` to `.env` and fill in `GCP_PROJECT` and `OPENROUTER_API_KEY`.

```sh
uv run evaluate.py --benchmark gpqa-diamond --model openrouter/openai/gpt-oss-20b --tasks 1 --seed 34
```

This runs the same gpt-oss-20b model and Terminus-2 agent used in the GPQA study. The example draws GPQA physics task 0. Increase `--tasks` for a longer evaluation. The default batch size is eight, with a smaller final batch when needed. The first draw uses the study's uniform warm-up. A single task gives a verifier reward; the interval requires at least two graded tasks.

The command provisions a Google Compute Engine VM, runs Harbor in Docker, copies the trial records into `runs/<vm-name>/`, and deletes the VM and boot disk. The run directory includes the input configuration, selected history model names, draw probabilities, verifier rewards, and score checkpoints. Running an evaluation incurs Google Cloud and OpenRouter charges. The default VM deadline is one hour; use `--vm-hours` for longer jobs. Keep the command running through retrieval. The cloud deadline also deletes the VM if the client disconnects.

| Argument | Use |
| --- | --- |
| `--benchmark` | `gpqa-diamond`, `aider-polyglot`, `terminal-bench-2.1`, or `skillsbench` |
| `--model` | OpenRouter model ID prefixed with `openrouter/` |
| `--history` | Defaults to [the Harbor history matrix](data/harbor-history.csv). Rows are matched by benchmark and task ID. The evaluator excludes columns matching the target OpenRouter model ID. |
| `--tasks`, `--batch-size`, `--seed` | Task budget, number of concurrent tasks, and task selection seed |
| `--project`, `--zone`, `--vm-hours` | Override the project in `.env`, the default `us-central1-a` zone, or the VM deadline |

The history CSV contains six base-model scores for 599 tasks across four benchmarks. Two additional GPQA columns hold earlier MiniMax and gpt-oss runs used in the study. Empty cells mean that history is unavailable for that benchmark. Benchmark versions are [pinned here](evaluation/benchmarks.json).

## Reproducibility

To reproduce the paper's stopping comparison for Nemotron 3.5 Super VL on GPQA Diamond, replay the 198 [saved outcomes](data/nemotron-gpqa-run1.csv) against the same history. This uses only uv and the repository data. The live command above collects fresh observations.

```sh
uv run --locked python experiments/harbor-reproduction/replay.py
```

The original run scored **169/198 (85.4%)**. Each method is replayed 300 times. The table reports the first eligible checkpoint with an interval within ±5 percentage points and how often that interval contained the full score.

| Method | Mean tasks at stopping | Coverage |
| --- | ---: | ---: |
| Adaptive selection with history | 74.0 | 91.3% |
| Random selection with history | 85.3 | 93.0% |
| Plain random sampling | 101.9 | 91.3% |

For a new full-bank evaluation, pass its local run directory to the same analysis:

```sh
uv run --locked python experiments/harbor-reproduction/replay.py --run runs/<vm-name>
```

The [Nemotron–Polyglot repeat](experiments/nemotron-polyglot-repeat/README.md) records the full evaluation command and reference comparison.

[Protocol and verification](experiments/harbor-reproduction/README.md) · [Estimation code](experiments/single-run-history-estimator/) · [Experiment index](experiments/README.md) · [Research notes](research/README.md)
