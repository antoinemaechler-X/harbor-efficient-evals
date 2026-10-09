# Statistical audits

Synthetic checks of prediction-assisted randomized continuation, exact binary
intervals, and cost allocation. These establish mathematical behavior on the
simulated banks, not savings on real agent runs.

| File | Purpose |
|---|---|
| `randomized_audit.py` | Estimator, uncertainty bounds, and audit allocation. |
| `exact_binary_audit.py` | Exact finite-population binary interval baseline. |
| `simulate_audits.py` | Seeded simulations; writes `results/synthetic_audits.csv`, `break_even.csv`, and `simulation_manifest.json`. |
| `test_randomized_audit.py` | Five tests of identities, coverage, and allocation. |
| `faq_oracle_check.py` | Separate exact enumeration; writes `results/faq_oracle_check.json`. |

From the repository root, with Python 3.11+ and dependencies from `requirements.txt`:

```bash
python3 -m unittest discover -s experiments/statistical-audits -p 'test_*.py'
python3 experiments/statistical-audits/simulate_audits.py
python3 experiments/statistical-audits/faq_oracle_check.py
```

The last two commands regenerate saved outputs. Interpretation:
[simulation notes](../../research/notes/experiments-and-data.md),
[statistical design](../../research/notes/statistical-design.md), and
[FAQ oracle question](../../research/notes/faq-oracle-check.md).
