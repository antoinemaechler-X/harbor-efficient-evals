# Nemotron on Aider Polyglot, independent rerun

**December 10, 2026 (Pacific), planned before launch.** Does the task-count saving reported for the first Nemotron run persist on fresh agent responses? Evaluate all 225 tasks, then compare stopping methods on the same new task outcomes. The original Polyglot run is the reference: 102/225 passed. At ±5 percentage points it used 103.01 tasks on average with adaptive selection and history, 114.21 with random selection and history, and 144.00 with plain random sampling (300 replays per method). The original live adaptive path first reached the target after 72 tasks.

The original comparison is available immediately from a clean checkout: `uv run --locked python experiments/harbor-reproduction/replay.py --benchmark aider-polyglot`. The command reports both random baselines, coverage, and the difference in mean tasks.

Use the original model and seed, six historical models, pinned Polyglot revision, Terminus-2, batches of eight, and the 45-minute agent limit. Reuse the original November 18 replay stream (seed 20261118, run index 18). The comparison is mean tasks at stopping, coverage against the new full-bank score, and the checkpoint on the actual live path. The complete rerun consumes 225 tasks even if an earlier checkpoint meets the target. Wall time and dollars incurred during the full run are reported separately.

```sh
uv run evaluate.py --benchmark aider-polyglot --model openrouter/nvidia/nemotron-3.5-super-vl \
  --tasks 225 --batch-size 8 --seed 3183486943371965360 --vm-hours 12
```

**December 10, recovery.** The initial worker stopped after 32 tasks. We copied the trial records, verified the four saved batches against the seeded draws, and resumed on the same VM from batch five under a system service. The interruption adds idle VM time to the end-to-end clock.

**December 11, stopped.** The last complete batch saved locally brought the run to 128 of 225 tasks. The first interval within ±5 percentage points occurred after 104 tasks (46.8% ±4.6 points). The controller was disabled and the VM was shut down on request. The partial bank cannot establish the repeat's full score or support the planned matched replay against plain random sampling.
