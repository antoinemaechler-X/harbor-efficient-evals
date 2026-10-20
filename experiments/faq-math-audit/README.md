# FAQ / PPI finite-bank mathematical audit

Completed **11 October 2026 (Pacific)**. Three groups of exact offline checks:

| Question | Method / result |
|---|---|
| Does frozen batching preserve PAI inference, and which variance diagnostic is well behaved? | Enumerate every path of a three-item/four-draw artificial bank. Batches 1/2/4 remain unbiased. Sample variance of corrected increments divided by draw count is exactly unbiased for estimator variance. A separate same-draw-fitting example is biased. |
| Can a nearly perfect predictor still yield bad normal intervals at 89 tasks? | Exact binomial/multinomial sums. On a 45/89-positive bank with one prediction error, 20 draws give 20.22% coverage for a nominal 95% increment-Wald interval. This is a stress case, not measured FAQ performance. |
| How do PPI++ weighting and cross-fitting transfer to a finite bank? | Enumerate 56 uniform subsets of an eight-item bank and 12 ordered samples of a four-item bank. Frozen weighting obeys the exact variance identity; same-sample tuning need not. Naive full-bank cross-PPI can be biased; including training labels exactly and correcting only the remainder repairs the example. |

Detailed assumptions, proofs, source links, and Harbor implications:
[technical note](../../research/notes/faq-oracle-check.md#follow-up-finite-bank-implementation-audit-11-october-2026).

- Code: [exact_checks.py](exact_checks.py), Python standard library only.
- Authoritative expanded output: [exact-checks-2026-10-11-v2.json](results/exact-checks-2026-10-11-v2.json).
- The retained [initial output](results/exact-checks-2026-10-11.json) contains the earlier all-zero predictor/one-positive-label version of the rare-error case. Its short predictor description is less explicit; v2 adds the balanced bank and cross-fitting check. No saved output was overwritten.
- [Primary source versions and hashes](../../research/sources/faq-ppi-exploration-2026-10-11.json).

All configurations are in the script and result JSON. Exact enumeration uses floating-point arithmetic; no RNG seed applies. Runtime was under one second on the local machine, Python 3.14.6. No model calls, cloud jobs, or paid experiments occurred.

To reproduce without replacing saved evidence:

```bash
python3 experiments/faq-math-audit/exact_checks.py --output /tmp/faq-math-audit-reproduction.json
```

The script refuses to replace an existing output. Internal assertions verify path probability mass, unbiasedness, the increment-variance identity, finite-population variance, and the cross-fitting counterexample. These are diagnostic mathematical examples; neither oracle weights nor memorizing artificial predictors are deployable benchmark methods. The user's sampling-without-replacement work is existing prior work, not a novelty claim here.

## Public-bank pilot/remainder replay

[two_stage_replay.py](two_stage_replay.py) additionally tests a useful practical question: can a small target pilot improve calibration enough to justify waiting before a larger parallel batch?

- **Input:** audited 11 × 500 SWE-bench outcomes and recorded historical costs from [historical replay](../historical-replay/README.md), with the target model excluded from history.
- **Design:** 100 total distinct labels, pilots of 0/10/25/50, 2,000 explicit seeds 202610110000–202610111999. Historical task-mean predictions, historical or pilot-fitted clipped slopes, honest remainder correction, and a deterministic combination that reuses the pilot's inferential information. All methods use the same paired selected tasks and costs.
- **Completed output:** [v2 manifest](results/two-stage-2026-10-11-v2/manifest.json), [154 metric rows](results/two-stage-2026-10-11-v2/metrics.csv), [exact 90-design check](results/two-stage-2026-10-11-v2/exact-tiny-bank.json). The initial [v1 output](results/two-stage-2026-10-11/manifest.json) is preserved; v2 adds the pilot-information combination and its checks.
- **Result:** mean held-out RMSE is 2.439 pp without a pilot; slope learning alone gives 2.725/2.779/3.304 pp for pilot sizes 10/25/50. Reusing pilot information reduces these to 2.595/2.464/2.446 pp, still no average improvement. This is a negative result for this simple adaptation, not for richer factor learning.
- **Validity:** conditional/unconditional unbiasedness and variance identities checked exactly on a small bank; reported normal coverage on public labels is approximate. Full labels used for variance diagnostics enter only after the design is chosen.

Requires NumPy (tested with 2.3.5 in the bundled Python runtime). Source versions, input hashes, costs, and outcome definitions are in the manifest. It took under one second locally and made no model or cloud calls. To preserve saved evidence:

```bash
python3 experiments/faq-math-audit/two_stage_replay.py --output /tmp/faq-two-stage-reproduction
```
