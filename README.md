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

**How many tasks would random sampling have needed?** From a clean checkout with uv installed, run the paper's Nemotron–Polyglot comparison locally:

```sh
uv run --locked python experiments/harbor-reproduction/replay.py --benchmark aider-polyglot
```

The replay uses the [225 original task scores](data/nemotron-polyglot-run1.csv) and the benchmark's six history models. For each method it draws tasks without replacement, checks the nominal 95% interval every eight tasks starting at 16, and stops at a half-width of ±5 percentage points. The two random methods use identical task orders. Plain random estimates the score with the sample mean; random with history adjusts that estimate using the earlier models. Adaptive selection uses history for both the draws and the estimate.

| Method | Mean tasks at stopping | Coverage of the full score |
| --- | ---: | ---: |
| Plain random sampling | 144.0 | 93.7% |
| Random selection with history | 114.2 | 95.7% |
| Adaptive selection with history | 103.0 | 92.3% |

Plain random stopped at 144 tasks in all 300 replays of these outcomes. Adaptive selection with history used **41.0 fewer tasks on average (28.5%)**. Coverage shows how often the interval at stopping contained the full score of 102/225. These numbers measure tasks under replay; the live evaluation ran all 225. The same command with `--benchmark gpqa-diamond` reproduces the paper's GPQA comparison (74.0 adaptive, 85.3 random with history, 101.9 plain random).

For a new full-bank evaluation, pass its local run directory to the same analysis:

```sh
uv run --locked python experiments/harbor-reproduction/replay.py --run runs/<vm-name>
```

The [Nemotron–Polyglot repeat](experiments/nemotron-polyglot-repeat/README.md) records the full evaluation command and reference comparison.

[Protocol and verification](experiments/harbor-reproduction/README.md) · [Estimation code](experiments/single-run-history-estimator/) · [Experiment index](experiments/README.md) · [Research notes](research/README.md)
