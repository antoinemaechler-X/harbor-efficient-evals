# Repeated-outcome variance replay

Completed **11 October 2026 Pacific / 12 October UTC**. Exact calculations from
cached public Marin success counts; no new downloads, simulation, model calls,
or cloud jobs. [Report](report.md) gives the findings and estimand limitations.

Question: how much uncertainty comes from selecting tasks versus attempts
within tasks, and does historical prediction still help when each selected task
gets only one attempt?

Input: 17 Delphi GSM8K model conditions × 1,319 tasks × 128 recorded attempts.
The binary flexible-extraction success counts come from the pinned archive in
the [earlier source audit](../historical-replay/results/delphi_pass128_feasibility.json).
Task alignment across models remains inferred from the archived loader and
gold-answer order. The primary within-model decomposition does not need it.

```bash
python3 -m unittest discover -s experiments/repeated-outcome-replay -p 'test_*.py'
python3 experiments/repeated-outcome-replay/analyze.py --output /tmp/repeated-outcome-fresh
```

Requires NumPy; tested Python 3.12.14 and NumPy 2.3.5. Existing result directories
are rejected. Three tests enumerate exact two-stage sampling designs, verify
census uncertainty and the equal-budget identity, and include a counterexample
to the claim that distinct tasks always dominate repeats for a finite bank.

[Results](results/2026-10-11/): compact counts, exact component/variance tables,
summaries, source revision/member hashes, and configuration. There are no seeds
because no Monte Carlo simulation is used.
At a complete task-and-attempt census, both variances are zero; CSV ratio/share
fields use zero as a sentinel there, not as a relative-efficiency claim.

The target is the **fixed recorded N×128 attempt-bank mean**, not a true success
probability, expected performance on new attempts, or generalization to new
tasks. Counts alone cannot reproduce original per-attempt order/identities.
