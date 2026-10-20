# Historical outcome replay

Completed **11 October 2026 Pacific / 12 October UTC**. No model inference,
training, cloud jobs, or paid API calls. Downloaded 647,261 bytes of public
SWE-bench outcome/metadata files and reused cached Marin/OpenThoughts data.

Question: can predictions trained only on other models reduce the variance of
estimating a fixed observed outcome-bank mean, and are the resulting intervals
calibrated? [Report](report.md) contains results and important negative findings.

| Input | Setup / evidence |
|---|---|
| SWE-bench Verified | 500 tasks × 11 model conditions, mini-SWE-agent v2.0.0; 13 source candidates, two excluded by explicit source-quality checks |
| Marin Delphi Stage-E | 1,319 GSM8K questions × five model arms, one flexible-extract binary outcome/question |
| Other cached candidates | OpenThoughts partial-identification bounds; 17 compatible-protocol Delphi pass@128 columns audited separately |

Run from the repository root with Python 3.11+ and NumPy (tested Python 3.12.14,
NumPy 2.3.5). Downloads/audit scripts use only the standard library.

```bash
python3 experiments/historical-replay/download_swe.py
python3 -m unittest discover -s experiments/historical-replay -p 'test_*.py'
python3 experiments/historical-replay/replay.py --output-tag NEW_TAG
python3 experiments/historical-replay/summarize.py --input experiments/historical-replay/results/NEW_TAG
python3 experiments/historical-replay/exact_interval_replay.py --output-tag NEW_EXACT_TAG
python3 experiments/historical-replay/exact_partition_replay.py --output-tag NEW_PARTITION_TAG
python3 experiments/historical-replay/joint_exact_replay.py --output-tag NEW_JOINT_TAG
python3 experiments/historical-replay/joint_exact_expectations.py --table-tag NEW_JOINT_TAG --output-tag NEW_EXPECTATIONS_TAG
python3 experiments/historical-replay/audit_cached_candidates.py
```

The replay refuses to overwrite an existing result directory. Cached candidate
audits require the earlier data-audit cache. Raw downloaded files stay in
ignored `raw/`; normalized small tables, immutable URLs, hashes, source audit,
seeds, and results are in `results/`.

- [Initial fixed-design results](results/2026-10-11/): retained negative allocation result.
- [Guarded allocation comparison](results/2026-10-11-guarded/): final seven-method comparison, 2,000 subsamples per target/design; seed `20261011`.
- [Exact binary intervals](results/2026-10-11-exact/): separate conservative confidence-interval benchmark.
- [Two/three/five-stratum exact intervals](results/2026-10-11-exact-partitions/): paired 100-label comparison on both banks; fewer strata reduce conservatism but no design beats exact uniform width.
- [Joint exact two-stratum intervals](results/2026-10-11-joint-exact/): Neyman likelihood-ratio region inversion; all 63,001 candidate nulls checked. [Exact expected widths/coverage](results/2026-10-11-joint-exact-expectations/) show modest gains for eight of eleven SWE targets at 100 labels.
- [Independent pilot-tuning sensitivity](results/2026-10-11-pilot-power/): 10/20/40 of 100 labels spent on honest target-specific power tuning; overlaps the more complete [two-stage audit](../faq-math-audit/README.md), which is the main reference for pilot recycling.
- [Source manifest](../../research/sources/historical-replay-2026-10-11.json).

This is a frozen prediction/control-variate study motivated by FAQ and PPI,
**not a reproduction of adaptive FAQ or PPI++**. Estimates target the saved
observed bank. Task-count equivalents and replayed historical costs are not
measured savings for new stochastic agent runs.

The optional `pilot_power_replay.py --output-tag NEW_PILOT_TAG` requires NumPy.
Including the partition/coverage and joint-region checks, this directory has twelve tests.
