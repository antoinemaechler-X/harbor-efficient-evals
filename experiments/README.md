# Experiments

Saved state as of **2026-10-09**; cloud progress below is a dated snapshot.

| Experiment | Question / setup | Saved status and evidence |
|---|---|---|
| [Statistical audits](statistical-audits/README.md) | Can randomized continuation estimate a fixed bank's score? Includes a separate FAQ oracle check. | Synthetic calculations and five mathematical tests; no measured agent savings. |
| [Public data audits](data-audits/README.md) | Which public outcome/trace banks support retrospective evaluation? | SWE/Tracebench, Marin, and OpenThoughts audits; see linked notes for limitations. |
| [TB2 pilot](harbor-pilot/README.md) | Qwen3-Coder + Terminus-2 on 10 selected tasks, local Docker. | Complete: 2/10 native passes; [summary](harbor-pilot/summary-10.json). |
| [TB4 local pilot](harbor-tb4/README.md) | Qwen3-Coder on 10 selected TB4 tasks. | Interrupted; [separate summary](harbor-tb4/local-interrupted-summary.json). |
| [TB4 cloud Qwen](harbor-tb4/cloud/README.md) | Same TB4 selection on native x86 Google Cloud. | Complete: 0/10; [results](harbor-tb4/cloud-results.md). |
| [TB4 cloud Luna](harbor-tb4/cloud/luna/README.md) | Luna + Codex on the same 10 tasks. | Complete: 0/10, including two integration failures; [results](harbor-tb4/luna-cloud-results.md). |
| [TB4 Luna repeats](harbor-tb4/cloud/luna-repeat/README.md) | Corrected provider config; 5 easier tasks + 15 repeat attempts. | Running at the Oct 9 19:06–19:09 UTC snapshot: 7 complete, 3 active, 10 pending. [Audit](harbor-tb4/audit-2026-10-09/report.md). |

## Where things live

Each offline experiment has scripts and compact `results/` tables together.
The Harbor directories keep their existing paths because viewers, deployed
jobs, and trace collectors use them.

Within Harbor experiments, `configs/` and batch/job JSON describe the protocol;
`run*.py` launch work, `status.py` reads local state, and `summarize.py` derives
summaries. `cloud/` contains deployment records, watchdogs, and trace retrieval
scripts. Its `luna/` and `luna-repeat/` folders are distinct runs, not duplicates.

Raw traces are local and ignored:

- `harbor-pilot/results/jobs/`: TB2 runs.
- `harbor-tb4/results/jobs/`: interrupted local TB4 runs.
- `harbor-tb4/results/cloud/`: cloud Qwen.
- `harbor-tb4/results/luna-cloud/`: first Luna run.
- `harbor-tb4/results/luna-repeat-cloud/`: corrected Luna run.

`harbor-tb4/audit-2026-10-09/` is a frozen investigation: `report.md` explains
findings; `official/`, `prior/`, `live/`, and `integration/` hold supporting
evidence. Copied runtime source and raw official trajectories are ignored.
Keep this snapshot separate from later run results.
