# Base benchmarks

Run any Harbor dataset with any model and get a task × model results table.
Created 2026-10-20 with Harbor 0.24.0 (Python 3.12).

## Results (2026-10-22 to 2026-10-23)

One pass per model per task, from `results/summary.csv` and
`results/benchmarks/`. A task with no scored attempt counts as 0. Thinking is each
vendor's default. Model cost is what the attempts kept in `results/jobs` cost;
for Haiku and Luna it is the agent's API-price estimate, since they ran on
Claude and ChatGPT subscriptions.

**Terminal-Bench 2.1** (rev 6, 89 tasks, 4x agent time limit):

| Model | Agent | Score | Passed | Unscored as 0 | Model cost |
|---|---|---|---|---|---|
| Qwen3.8 Flash | terminus-2 | 0.809 | 72 | 0 | $8.94 |
| GLM 5.3 Flash | terminus-2 | 0.809 | 72 | 0 | $11.78 |
| DeepSeek V4.1 Flash | terminus-2 | 0.787 | 70 | 0 | $9.05 |
| Claude Haiku 5.5 (medium) | claude-code | 0.764 | 68 | 3 | ($6.44) |
| MiMo V2.6 Flash | terminus-2 | 0.753 | 67 | 0 | $5.65 |
| GPT-6 Luna (medium) | codex | 0.506 | 45 | 2 | ($1.42) |

**Aider Polyglot** (`aider-polyglot@1.0`, 225 tasks, 45 min agent limit):

| Model | Agent | Score | Passed | Unscored as 0 | Model cost |
|---|---|---|---|---|---|
| Qwen3.8 Flash | terminus-2 | 0.867 | 195 | 3 | $4.20 |
| GLM 5.3 Flash | terminus-2 | 0.853 | 192 | 3 | $3.41 |
| DeepSeek V4.1 Flash | terminus-2 | 0.667 | 150 | 6 | $4.24 |
| Claude Haiku 5.5 (medium) | claude-code | 0.627 | 141 | 13 | ($1.27) |
| MiMo V2.6 Flash | terminus-2 | 0.511 | 115 | 14 | $2.57 |
| GPT-6 Luna (medium) | codex | 0.476 | 107 | 19 | ($0.49) |

**GPQA Diamond** (`gpqa-diamond@1.0`, 198 questions, 60 min agent limit):

| Model | Agent | Score | Passed | Model cost |
|---|---|---|---|---|
| Qwen3.8 Flash | terminus-2 | 0.914 | 181 | $1.11 |
| DeepSeek V4.1 Flash | terminus-2 | 0.894 | 177 | $1.93 |
| GLM 5.3 Flash | terminus-2 | 0.869 | 172 | $2.88 |
| GPT-6 Luna (medium) | codex | 0.854 | 169 | ($0.24) |
| Claude Haiku 5.5 (medium) | claude-code | 0.823 | 163 | ($0.49) |
| MiMo V2.6 Flash | terminus-2 | 0.717 | 142 | $0.41 |

GPQA has been public since 2023, so these scores may partly reflect training
exposure; no answer leak was found in the task setup. Setup failures there
were rerun once, so every question has one answer per model: Claude Code and
Codex installs timed out with 16 containers installing at once (Haiku 44,
Luna 65; rerun 4 at a time with `--agent-setup-timeout-multiplier 3`), one
Qwen question hit a provider rate limit, and 9 GLM questions were cut off when
its job stopped early. A second GLM job that appeared on the same VM repeated
already-answered questions and is set aside.

**SkillsBench** (`benchflow/skillsbench`, 87 tasks, each task's own time
limits, run 2026-10-23). Some tasks give partial credit, so points are a sum
of fractional rewards:

| Model | Agent | Score | Points | Unscored as 0 | Agent timeouts | Model cost |
|---|---|---|---|---|---|---|
| Claude Haiku 5.5 (medium) | claude-code | 0.418 | 36.4 | 4 | 3 | ($3.86) |
| DeepSeek V4.1 Flash | terminus-2 | 0.385 | 33.5 | 3 | 24 | $4.65 |
| GLM 5.3 Flash | terminus-2 | 0.373 | 32.5 | 3 | 38 | $4.19 |
| MiMo V2.6 Flash | terminus-2 | 0.334 | 29.0 | 3 | 30 | $2.37 |
| GPT-6 Luna (medium) | codex | 0.302 | 26.3 | 3 | 0 | ($0.69) |
| Qwen3.8 Flash | terminus-2 | 0.300 | 26.1 | 3 | 53 | $3.20 |

- The open models often ran out of time while still working (Qwen on 53 of
  87 tasks). Those count as failures, graded on what was done by then. No
  longer limits were given, so this table partly measures speed.
- Unscored for everyone: `earthquake-phase-association` and
  `seismic-phase-picking` (image build fails: `seisbench` imports the removed
  `pkg_resources`) and `bike-rebalance` (the container has no internet, so
  Claude Code, Codex and terminus-2's tmux cannot install). Haiku's fourth is
  `suricata-custom-exfil`: the image ships a broken `/opt/claude-code`, so
  Claude Code exits at once (same on a rerun).
- Rerun once with `--environment-build-timeout-multiplier 3` (environment did
  not start within 10 minutes, so the model never saw the task):
  `fix-druid-loophole-cve` (GLM, MiMo, Haiku, Luna), `lean4-proof` (all but
  Qwen), `latex-formula-extraction` (Luna). Qwen needed no reruns; its
  four upstream rate limits were retried by the agent.
- Oracle check (reference solutions, job `2026-10-23__08-04-58` plus a
  rerun): 71 of 87 pass. Of the 16 that do not, 10 are solved by at least one
  model, so their reference solutions, not the tasks, are broken. Six tasks
  no model solved and the oracle failed: the three unscored ones above,
  `fix-build-agentops`, `reserves-at-risk-calc` and `video-silence-remover`.
  On the 71 oracle-passing tasks the order is Haiku 0.414, DeepSeek 0.333,
  GLM 0.321, MiMo 0.298, Luna 0.286, Qwen 0.260.

How the passes were assembled (raw evidence is kept, never deleted):

- Terminal-Bench timeouts at the normal limit were rerun once at 4x (DeepSeek,
  Qwen, MiMo; GLM, Haiku and Luna ran at 4x from the start); `collect.py`
  replaces each original timeout with the longer attempt.
- GLM's first full run (2026-10-22 06:06 UTC) quit early on many tasks: on 23
  tasks the other three open models all solved, it took a median of 4 steps,
  against 10 in reruns. Its 49 failures were rerun once (23 with default
  routing, 26 more later) and replace the originals, which are in
  `~/harbor-jobs/base-benchmark-excluded`. Only failures got a second try, so
  GLM's 72/89 may be a few tasks high. A Z.AI-pinned rerun of the 23 also
  passed 21 (`~/harbor-jobs/glm-provider-pilot`).
- Unscored Terminal-Bench tasks are setup errors: `qemu-alpine-ssh` and
  `qemu-startup` (Debian 11 images where Claude Code's and Codex's Node.js
  install fails) and one Claude Code install timeout (`overfull-hbox`).
- Unscored Polyglot tasks are almost all C++ code that did not compile: the
  C++ grader exits without a reward then. The C++ stubs are empty and the
  hidden tests fix the class and function names, so these tasks partly test
  whether a model recalls Exercism's names.

## Setup

1. Add your key to `.env` (copied from `.env.example`, ignored by Git).
2. Start Docker Desktop. Every task runs in a container.
3. The `.venv` is already created. To recreate it:
   `uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt`
   (Python 3.15 fails to build one of Harbor's dependencies.)

## Run

`run.sh` passes its arguments to `harbor run`, loads `.env`, and uses the
`terminus-2` agent unless you give `-a` or `-c`. Raw jobs go to
`~/harbor-jobs/base-benchmark` (override with `HARBOR_JOBS_DIR`), and
`results/jobs` links there, because Docker rejects mount paths containing `:`
and this repo's path has one.

```sh
./run.sh -d terminal-bench/terminal-bench-2-1@6 -a oracle -i terminal-bench/fix-git   # free check, should pass
./run.sh -d terminal-bench/terminal-bench-2-1@6 -m openrouter/qwen/qwen3.8-flash -i terminal-bench/fix-git -n 2
./run.sh -d terminal-bench/terminal-bench-2-1@6 -m openrouter/openai/gpt-6-luna --effort medium
```

- `-i <task>` picks tasks (repeatable, globs allowed), `-l N` takes the first N
  in the dataset's listed order, and `-n N` sets how many trials run at once.
- Hub task names include the organization, so filter with
  `-i terminal-bench/fix-git` or `-i '*/fix-git'`; a bare `fix-git` matches nothing.
- Use the dataset's revision number after `@`; the version shown on the Harbor
  hub (for example `2.0.2`) does not resolve.
- Free OpenRouter models allow 20 requests a minute and 50 a day, or 1,000 a
  day once $10 of credits have been bought. Keep `-n` at 2 or less for them.

## Run on Google Cloud

`cloud.sh run` takes the same arguments as `run.sh` but runs them on a fresh
x86 VM (default `e2-standard-16`: 16 vCPUs, 64 GB), so your laptop can be off.

```sh
./cloud.sh setup <new-project-id> <billing-account-id>   # once; writes cloud.env
./cloud.sh run -d terminal-bench/terminal-bench-2-1@6 -m openrouter/deepseek/deepseek-v4.1-flash -n 16
./cloud.sh status        # VM state, trials started/finished, scores
./cloud.sh logs          # follow the job log
./cloud.sh view          # harbor view through an SSH tunnel
./cloud.sh fetch         # copy jobs to ~/harbor-jobs/base-benchmark and rebuild the CSVs
./cloud.sh delete        # delete the VM and disk, only after a complete fetch
```

- The VM turns itself off in four ways: two minutes after `run.sh` exits
  (success or failure); after 30 minutes with no job running (an idle
  watchdog started on every boot); `cloud.sh run` stops it if setup fails or
  is interrupted; and Google stops it after `MAX_RUN` (24 h) regardless. A
  stopped VM (`TERMINATED` in `./cloud.sh list`) still pays for its disk
  until `delete`. Set `MAX_RUN=6h ./cloud.sh run ...` for shorter jobs.
- `fetch` starts a stopped VM, copies everything, never overwrites local
  files, and stops the VM again. `delete` refuses until a fetch copied every
  file after the job ended (`--force` discards results).
- Settings live in `cloud.env` (ignored by Git): see `cloud.env.example`.
  `.env` is copied to the VM readable by root only.
- To run the `codex` agent on a ChatGPT plan instead of an API key, add
  `CODEX_AUTH_JSON=~/.codex/auth.json` before `./cloud.sh run`; the login is
  copied root-only too. For the `claude-code` agent on a Claude plan, put
  `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`) and
  `CLAUDE_FORCE_OAUTH=1` in `.env`. Both agents run inside the task
  container, so the login is visible to the model there.
- New projects can have low CPU quotas; `setup` prints them. Raise the regional
  `CPUS` quota in the console if it is below the machine size.

## Outputs

After every run, `collect.py` rebuilds these from all jobs (run it alone with
`.venv/bin/python collect.py`):

| File | Contents |
|---|---|
| `results/summary.csv` | One row per benchmark and model: score, passed, tasks, unscored tasks counted as 0, cost |
| `results/benchmarks/<dataset>.csv` | One row per task, one column per model: the reward, 0 if unscored |
| `results/trials.csv` | One row per trial: task, model, attempt, status, reward, exception, tokens, cost, time |

- Every job in `results/jobs` counts. To leave a job out, move it out of
  `~/harbor-jobs/base-benchmark` and rerun `collect.py`.
- The oracle (`-a oracle`, reference solutions) appears only in `trials.csv`.
- Results are keyed by task name (for example `fix-git`), not by number, so
  they map to tasks exactly whatever order the trials ran in.
- Harbor names trials `<task>__<random>`; attempts are numbered by start time.
- A trial is **scored** when it has a reward and its only exception, if any,
  is an agent timeout (Harbor still grades those). Anything else, such as a
  rate-limit error, is an **error**: it stays in `trials.csv` and is left out
  of the tables instead of counting as a failure.
- To keep time limits from deciding results, rerun a model's timed-out tasks
  with a longer limit, for example `--agent-timeout-multiplier 4 -i <task> ...`.
  Each original timeout then gets status `replaced`: it stays in
  `trials.csv` (with its `timeout_multiplier`) but leaves the tables, and the
  longer attempt counts instead. A longer attempt that ends in an error
  replaces nothing; retry it. Rerun every timeout, including ones that
  passed anyway, or scores drift upward.
- A model column combines the model, any `--effort`, and the agent if it is
  not `terminus-2`.
- The `results/jobs` link is ignored by Git; the CSVs can be committed.

## Caveats

- Terminal-Bench images are x86-only, so on an Apple-silicon Mac they run
  under emulation: slower, and slow tasks can hit their time limits. Use an
  x86 Linux machine for full runs.
- Harbor's cost column may be empty for models LiteLLM has no prices for;
  check the OpenRouter dashboard for spending.

Tests: `python3 -m unittest test_collect` (offline, synthetic results).
