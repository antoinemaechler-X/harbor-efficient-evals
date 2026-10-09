# Native Harbor pilot

Two sequential Terminal-Bench 2.0 tasks: `fix-git` and
`nginx-request-logging`, using Harbor 0.24.0, local Docker, built-in
Terminus-2, and `openrouter/qwen/qwen3-coder`.

The frozen registry preserves upstream task commit
`69671fbaac6d67a7ef0dfec016cc38a64ef7a77c`. Instructions, graders, images,
resource limits, and 900-second agent/verifier timeouts are unchanged.
There are no extra agent hints or imposed turn limits. One attempt per task.
OpenRouter routes by price with maximum input/output prices of $0.30/$2.00
per million tokens. This routing constraint is recorded in each config.

Run from the repository root:

```bash
python3 experiments/harbor-pilot/run.py
```

Requires Harbor on PATH, a running Docker engine, and `OPENROUTER_API_KEY`
in the root `.env`. The runner loads only the OpenRouter key into Harbor.
Use fresh job names before rerunning: existing jobs are not overwritten.

The external watchdog checks OpenRouter key usage and live Harbor trajectory
costs every five seconds, using the higher total. The original two-task run had
a $5 threshold; the expanded ten-task pilot uses a $4 cumulative threshold and
a $2 target. Exceeding the selected threshold stops the active job and prevents
the next one. Three consecutive billing-check failures also stop execution.
Usage reporting delays and requests already in flight can cause overshoot.
Other simultaneous use of the same key counts conservatively toward the cap.
This watchdog does not modify Harbor or its model/agent implementation.

## Expanded ten-task pilot

The initial two trials are reused, with eight new single-attempt tasks from the
same frozen benchmark revision. All eight use one CPU, 2 GB memory, and the
original 900-second agent timeout. Tasks are run sequentially in this order:

| Additional task | Upstream difficulty | Focus |
| --- | --- | --- |
| log-summary-date-ranges | medium | Log aggregation and date arithmetic |
| cancel-async-tasks | hard | Python concurrency and cancellation cleanup |
| db-wal-recovery | medium | SQLite write-ahead-log recovery |
| fix-code-vulnerability | hard | Find and repair a vulnerability in Bottle |
| openssl-selfsigned-cert | medium | Certificate generation and verification |
| build-cython-ext | medium | Cython compilation and NumPy compatibility |
| query-optimize | medium | SQL query performance with identical output |
| polyglot-c-py | medium | One program accepted by both C and Python |

The selected task list and budget are in `batch-10.json`. Launch command used:

```bash
python3 experiments/harbor-pilot/run.py --limit 4 --prior-cost 0.10959016 \
  log-summary-date-ranges cancel-async-tasks db-wal-recovery \
  fix-code-vulnerability openssl-selfsigned-cert build-cython-ext \
  query-optimize polyglot-c-py
```

The runner refuses existing job directories to prevent accidental paid reruns.
Use `python3 experiments/harbor-pilot/status.py` for a read-only local snapshot.
Budget-stop behavior was checked with simulated usage above $4: no job launched.

The host and Docker engine are ARM64; the upstream prebuilt SQL task image is
AMD64 and runs under emulation. Preserve this caveat when interpreting timing
or verifier timeouts; these are local exploratory runs, not standardized
performance measurements on native x86 hardware.

The certificate task's certificate checks passed, but its verification script
failed under the grader's Python with `ModuleNotFoundError: cryptography`.
This is a dependency/environment interaction requiring separate diagnosis;
the binary reward alone should not be described as invalid certificate creation.

Outputs:

- `results/monitor.json`: current task, spending, and watchdog status (local only).
- `results/*.log`: Harbor console output (local only).
- `results/jobs/`: native Harbor job/trial configs, locks, results, agent
  trajectories, terminal recordings, and verifier logs. The ten completed Qwen
  jobs are committed as examples; other job directories remain ignored by default.

These are exploratory single-attempt results, not a representative benchmark
score. Inspect the trace alongside the reward: for example, the upstream
`fix-git` grader checks final file contents, not the entire Git workflow.
The evaluated agent receives only the original task instruction, not this
research commentary or the inspected grader source.

## First results

The first two runs completed with no infrastructure errors. Total model cost
reported by Harbor was $0.10959016, about eleven cents.

| Task | Native reward | Total trial time | Agent turns | Model cost |
| --- | --- | --- | --- | --- |
| fix-git | 1 (pass) | 134.76 seconds | 22 | $0.02508422 |
| nginx-request-logging | 0 (fail) | 144.26 seconds | 41 | $0.08450594 |

Nginx passed seven of eight verifier checks. The log-format check failed:
the generated log lines contained literal backslashes before the status code
and other values. We preserved the failed result without intervention or rerun.
See `summary.json` for tokens, timings, and local trace paths.

The complete example traces are included in this repository:

- [Successful Git recovery trajectory](results/jobs/qwen-fix-git/fix-git__U4sdXTR/agent/trajectory.json)
- [Failed Nginx trajectory](results/jobs/qwen-nginx-request-logging/nginx-request-logging__jHGcsqo/agent/trajectory.json)
- [Nginx verifier output](results/jobs/qwen-nginx-request-logging/nginx-request-logging__jHGcsqo/verifier/test-stdout.txt)

After cloning the repository and installing Harbor, run this from the repository
root to inspect the examples in Harbor's native viewer. Viewing saved traces
requires no API keys, Docker containers, or paid model calls:

```bash
harbor view experiments/harbor-pilot/results/jobs --host 127.0.0.1 --port 8088
```

The task containers were removed by Harbor after completion. Downloaded Docker
images remain cached for subsequent experiments. All ten example job directories
were checked for credentials before being committed. Their original Harbor
metadata includes paths from the machine that ran them.

## Ten-task results

All ten selected tasks finished with no agent or verifier timeout and no Harbor
execution exception. Two passed the native binary grader. Total model cost was
**$0.40792628**, confirmed by both Harbor and OpenRouter. The eight additional
tasks cost $0.29833612. Total trial time across both batches was 44 minutes
44 seconds; the SQL verifier alone took 12 minutes 35 seconds.

| Task | Reward | Checks passed | Trial time | Cost |
| --- | --- | --- | --- | --- |
| fix-git | 1 | 2/2 | 2m 15s | $0.0251 |
| nginx-request-logging | 0 | 7/8 | 2m 24s | $0.0845 |
| log-summary-date-ranges | 0 | 1/2 | 1m 58s | $0.0354 |
| cancel-async-tasks (hard) | 1 | 6/6 | 3m 56s | $0.0187 |
| db-wal-recovery | 0 | 5/7 | 4m 8s | $0.0220 |
| fix-code-vulnerability (hard) | 0 | 4/6 | 4m 17s | $0.0713 |
| openssl-selfsigned-cert | 0 | 5/6 | 1m 43s | $0.0117 |
| build-cython-ext | 0 | 9/11 | 5m 46s | $0.0607 |
| query-optimize | 0 | 5/6 | 14m 24s | $0.0074 |
| polyglot-c-py | 0 | 0/1 | 3m 53s | $0.0711 |

Failure observations (the original rewards have not been changed):

- Nginx: literal backslashes in the log fields caused the format check to fail.
- Log aggregation: counts differed from the verifier, including today's ERROR
  count (414 produced versus 370 expected). Root cause has not been independently audited.
- Database recovery: missing records and WAL recovery checks failed; the trace
  shows the agent resorting to guessed values after unsuccessful recovery.
- Vulnerability repair: the agent changed expression loading, while the verifier
  expected CWE-93 reporting and rejection of invalid HTTP header names.
- Certificate: five certificate/file checks passed; the script depended on
  `cryptography`, unavailable in the verifier's Python environment. This deserves
  a separate environment/dependency diagnosis before attributing the failure.
- Cython: the example worked, but a remaining NumPy compatibility error and one
  repository test failed.
- SQL: outputs matched, but median runtime was 1.459s versus the reference's
  1.051s (required at most 1.05 times reference). These are local emulated timings.
- Polyglot: after repeated attempts, the agent submitted C code that did not
  also execute correctly as Python.

See [summary-10.json](summary-10.json) for exact metrics and trace paths. Regenerate
it with `python3 experiments/harbor-pilot/summarize.py`. These ten selected tasks
are a diagnostic pilot, not a representative overall Terminal-Bench score.
