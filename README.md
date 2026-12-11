# Efficient agent evaluation with Harbor

How many tasks do you need to run to estimate an agent's benchmark score? This CS329Z project uses historical task scores to choose batches and estimate the full score as new results arrive.

## Reproduce a paper result

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), clone this repository, and run the following from its root on macOS or Linux. On first use, uv downloads Python 3.12 if needed and installs the locked dependencies. The replay uses only the two CSVs in this repository.

```sh
./reproduce
```

**Nemotron 3.5 Super VL on GPQA Diamond.** The original run scored 169/198 (85.4%). The command recomputes 300 seeded replays per method. Each replay stops at the first eligible checkpoint where the nominal 95% interval is within ±5 percentage points. Coverage is the fraction of stopping intervals containing the completed run's score.

| Method | Mean tasks at stopping | Coverage |
| --- | ---: | ---: |
| Adaptive selection with history | 74.0 | 91.3% |
| Random selection with history | 85.3 | 93.0% |
| Plain random sampling | 101.9 | 91.3% |

These are replay results for one model on one benchmark. [Protocol and provenance](experiments/harbor-reproduction/README.md)

## Run one new task

Start Docker with the Compose plugin. Copy the example below, then set `OPENROUTER_API_KEY` in the new file.

```sh
cp .env.example .env
```

```sh
./reproduce --live
```

Harbor runs Gemini 2.5 Flash-Lite on GPQA Diamond physics task 0 through OpenRouter. It prints the historical pass count, the new verifier reward, and model cost when available. Each invocation writes a fresh directory under `runs/`. The task runs locally in Docker and uses paid model calls. A December 10 check took 18 seconds of Harbor runtime and cost about $0.0017 in model usage. Fresh outcomes and prices can vary.

## Data and code

| Location | Contents |
| --- | --- |
| [Harbor history matrix](data/harbor-history.csv) | One row per benchmark and task, with six base model scores across 599 tasks. Two additional GPQA columns record earlier runs used by the Nemotron replay. |
| [Nemotron outcomes](data/nemotron-gpqa-run1.csv) | The held-out run's 198 verifier rewards, matched to GPQA history rows by task ID. |
| [Reproduction experiment](experiments/harbor-reproduction/README.md) | Replay protocol, pinned live task, saved check and scripts. |
| [Estimators](experiments/single-run-history-estimator/) | Adaptive selection and history-adjusted estimation used by the replay. |
| [Experiment index](experiments/README.md) and [research notes](research/README.md) | Earlier experiments, baselines, Harbor pilots, and their limitations. |
