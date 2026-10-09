# Terminal-Bench 2.0 pilot

Qwen3-Coder via OpenRouter and Harbor 0.24.0 Terminus-2, on ten selected tasks.
The initial two-task run was extended by eight fresh tasks. Complete: **2/10
native passes**, $0.40792628 model cost. [Results and caveats](results.md);
[exact summary](summary-10.json).

`registry.json` pins task revision `69671fbaac6d67a7ef0dfec016cc38a64ef7a77c`;
`configs/` holds per-task settings and `batch-10.json` records the expanded
selection and budget. Original prompts, graders, resources, and 900-second
agent/verifier timeouts were preserved. One attempt per task, sequential local
Docker. ARM64 host / AMD64 emulation affects timing, particularly SQL grading.

From the repository root:

```bash
python3 experiments/harbor-pilot/status.py
harbor view experiments/harbor-pilot/results/jobs --host 127.0.0.1 --port 8088
```

`run.py` launches paid work; requires Harbor, Docker, and `OPENROUTER_API_KEY`
in root `.env`. It refuses existing job directories. The original two-task
watchdog limit was $5; the expanded pilot used $4 cumulative with a $2 target.
Provider usage and trajectory costs are checked every five seconds; three
billing-read failures stop work. Reporting delays can overshoot the threshold.

Raw jobs, trajectories, recordings, and verifier logs stay in ignored
`results/jobs/`; `results/monitor.json` is local watchdog state. The summaries
are retained in Git. `summarize.py` regenerates `summary-10.json` from local
traces. Don't relaunch completed jobs to regenerate a report.
