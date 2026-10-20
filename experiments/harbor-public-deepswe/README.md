# Public Harbor DeepSWE trial audit

Completed **12 October 2026**. Question: can public Harbor results supply
task outcomes and measured durations without running an agent?

Yes: [three public jobs](https://hub.harborframework.com/users/discobot/jobs)
yield **1,017 trials = 113 tasks × three scaffolds × three repetitions**.
All use GPT-6 Astra xhigh and the same DeepSWE 1.1 dataset digest. This is
one base model with different scaffolds, not three independent model releases.

| Scaffold | Binary labels | Successful labels | Mean trial duration | Median |
|---|---:|---:|---:|---:|
| Pi 0.85.1 | 339/339 | 236 | 15.63 min | 14.11 min |
| Codex 0.154.0 / 0.155.1 | 338/339 | 234 | 13.14 min | 12.27 min |
| Unreal Agent 53dc601 | 339/339 | 244 | 13.06 min | 12.07 min |

Duration is `finished_at - started_at` for the recorded trial lifecycle, including
environment and verification; it is not pure inference time or Muse Wonder's
runtime. Job spans of 13.8/114.4/113.9 hours include scheduling gaps and must not
be divided by trial count to estimate latency. Each config requests concurrency
12. Recorded costs are historical: no evaluation or paid service was launched.

The Codex job has mixed agent versions and one `VerifierTimeoutError`. Its missing
binary reward stays blank. `task_means.csv` requires all three labels, so that
task's Codex mean remains missing; it is not a complete 113×3 score matrix.
The Hub's default displayed reward is **f2p**, not necessarily binary task success.
We separately extract the named `reward` metric and retain f2p/p2p/partial scores.
Logical repetitions are not identified by the execution retry counter; no
cross-scaffold seed alignment is asserted.

The [manifest](results/2026-10-12/manifest.json) records public page URLs, hashes,
dataset digest, configs, counts and output hashes. [trials.csv](results/2026-10-12/trials.csv)
retains outcomes/status/cost/timestamps; [task_means.csv](results/2026-10-12/task_means.csv)
targets the three saved repetitions. Per-trial locks and full trajectories were
not downloaded. These artifacts are for source assessment, not measured FAQ gains.

`python3 experiments/harbor-public-deepswe/audit.py --download` uses only the
standard library and public page reads. It refuses an existing result directory;
preserve completed evidence and change the output/date for a new snapshot.
Raw HTML (1,995,946 bytes) is ignored in `research/cache/`.

The larger [official DeepSWE audit](../deepswe-public-replay/README.md) supplies
many more model conditions and is the preferred prospective replay source.
