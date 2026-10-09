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

The external watchdog checks OpenRouter key usage every five seconds. The
target is $2 across both tasks; exceeding $5 stops the active job and prevents
the next one. Three consecutive billing-check failures also stop execution.
Usage reporting delays and requests already in flight can cause overshoot.
Other simultaneous use of the same key counts conservatively toward the cap.
This watchdog does not modify Harbor or its model/agent implementation.

Outputs:

- `results/monitor.json`: current task, spending, and watchdog status (local only).
- `results/*.log`: Harbor console output (local only).
- `results/jobs/`: native Harbor job/trial configs, locks, results, agent
  trajectories, terminal recordings, and verifier logs. The two completed Qwen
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
images remain cached for subsequent experiments. Both example job directories
were checked for credentials before being committed. Their original Harbor
metadata includes paths from the machine that ran them.
