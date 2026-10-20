# Small-bank planning

Offline exact calculations, completed 11 October 2026 (Pacific), for three
practical questions: how much of a small fixed bank is needed for a narrow
interval, which uncertainty remains after every task has been run, and why
reporting only fast-completed jobs biases evaluation.

Uses Python 3.11+ and NumPy (through the existing exact-interval implementation).
No datasets, inference API calls, or cloud resources are used. No random seed:
all calculations are exact enumeration or analytic formulas.

```bash
python3 -m unittest discover -s experiments/small-bank-planning -p 'test_*.py'
python3 experiments/small-bank-planning/planning.py --output /tmp/small-bank-fresh
```

The output directory must be empty, to preserve completed evidence. Saved
[results](results/2026-10-11/) include interval profiles, precision thresholds,
changed-task detection probabilities, stochastic-noise decompositions, and a
manifest with source hashes. Interpretation and derivations are in
[statistical design](../../research/notes/statistical-design.md).

The 89-, 100-, and 500-item sizes are illustrative; these calculations do not
estimate the outcomes or performance of any benchmark. Exact fixed-n intervals
are neither confidence sequences nor intervals for new stochastic attempts.
