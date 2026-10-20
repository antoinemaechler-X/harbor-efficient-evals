# Public DeepSWE v1.1 outcome bank

**12 October 2026: data audit complete. No inference or FAQ experiment run.**
Question: can the benchmarks used in Meta's Muse Wonder release supply a free,
aligned historical bank? Datacurve publishes [trial metadata](https://deepswe.datacurve.ai/artifacts/v1.1/trials.json)
and a [configuration leaderboard](https://deepswe.datacurve.ai/artifacts/v1.1/leaderboard-live.json).
The retrieved leaderboard snapshot is dated **22 September 2026**, before
Wonder. It contains 31,617 trials, 70 model/effort configurations, 28 model names,
and 113 tasks, all using mini-swe-agent. This offers model diversity and repeats,
but does not enlarge the task population or contain a Wonder target.

## Results and outcome definition

[Audit and source hashes](results/2026-10-12-audit/audit.json) record the exact
source files, metadata, and output hashes. [Conditions](results/2026-10-12-audit/conditions.csv)
separate model, effort, source, counts, and historical timing.

- `trials.csv.gz`: compact CSV, all trials, raw reward/score, explicit error type,
  normalized declared score, timestamps, published cost, and source identity.
- `complete_four_task_means.csv`: **113 × 37** complete score matrix, covering
  **22 model names**. Each value averages four fixed recorded scored outcomes.
- `complete_four_attempts.csv`: 452 rows (113 tasks × four local attempt ordinals)
  by the same 37 configurations, with binary declared outcomes.
- `complete_four_raw_rewards.csv`: preserves missing native rewards in that
  same bank; `raw_reward_complete_task_means.csv` restricts to the 34 configurations
  with four nonmissing raw rewards on every task.
- `all_observed_task_means.csv` and `scored_attempt_counts.csv`: all 70 columns,
  with unequal attempt counts explicit. Equal-task means here can differ from
  the publisher's attempt-pooled score.
- [Cohorts](results/2026-10-12-audit/cohorts.json) include a trial-summary-only
  sensitivity, excluding the five Astra effort columns supplied through
  `verified_openai_handoff`.

The publisher marks **31,462** trials scored and **155** as excluded errors.
Only explicit `included_in_score=true` plus `outcome=pass/fail` becomes 1/0;
excluded errors remain blank. Six included rows have null `score_value` despite
an explicit fail disposition; raw fields remain untouched. Recomputed counts
and scores agree with **all 70** leaderboard rows. Agent timeouts/context
failures count as scored failures under this endpoint; provider/verifier/network
errors are excluded. These are declared benchmark outcomes, not a claim that
every zero came from completed grading.

Most records lack the publisher's whole-bank `run_attempt` field. Our attempt
ordinals merely sort each task/configuration by start time and trial ID; they
must not be treated as synchronized seed/run labels across tasks or models.
Public costs are publisher estimates, possibly repriced, not billing records.
The [task repository](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea)
contains exactly the same 113 task IDs; the downloaded outcome snapshot's
version is v1.1, and no claim of matching all later task-code edits is made.

## Reproduction

Raw downloaded sources stay ignored under
`research/cache/muse-wonder-audit-2026-10-12/`. Retrieve the three public source
URLs named in `audit.json` into the filenames used by `extract.py`; exact hashes
are enforced for both outcome artifacts, and the task inventory revision is
checked. Then run from the repository root:

```sh
python3 -m unittest discover -s experiments/deepswe-public-replay -p 'test_*.py'
python3 experiments/deepswe-public-replay/extract.py --output /tmp/deepswe-audit-fresh
```

The extractor refuses an existing output directory. No external dependencies
or model/API credentials are needed. Download size of the trial table is
51,023,870 bytes; it is not copied into Git. Compact outputs preserve its useful
statistical fields without downloading trajectories.

For future replay, hold out **all effort configurations of a target model**;
otherwise sibling efforts leak target-model information. Freeze budgets before
seeing targets, account for the 113-task population under the chosen design,
and distinguish sampling tasks from sampling their four recorded attempts.
Use a finite population correction for sampling without replacement, not for
independent with-replacement FAQ draws. The complete cohort
is selected retrospectively using outcome availability. It is a conditional
recorded bank, not an estimate of fresh success probabilities or a prospective
deployment protocol. See the [source audit](../../research/sources/muse-wonder-benchmark-audit-2026-10-12.json)
and [data-source note](../../research/notes/evaluation-data-sources.md).
