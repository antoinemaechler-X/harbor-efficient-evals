# Matched SWE-bench PPI-style comparison

Protocol dated **12 October 2026**. Offline comparison using the completed
[batch-ten study](../swe-full-replay/README.md#batch-ten-study-and-report): the
same five held-out targets, fourteen historical conditions per target, 2,294
tasks, budgets 20/50/100/200/400, and 200 paired randomizations. No new agent
attempts, paid APIs, or cloud jobs. This is an exploratory regression suite;
the five targets have already been inspected.

## Methods and interpretation

All new methods draw uniformly with replacement and estimate
`mean(y_sample) + lambda * (mean(f_bank) - mean(f_sample))`. The prediction bank
is known exactly; no independent unlabeled-sample variance term or finite
population correction is added. Draws can repeat tasks and reuse their fixed
recorded labels. The endpoint remains the full-denominator submission-resolution
score, including official missing/error nonresolution as zero.

| Predictor | Coefficient |
|---|---|
| Mean of fourteen historical outcomes per task | 1; nested leave-one-historical-model slope; same-sample target slope; two-fold crossfit target slope |
| Existing rank-2 FAQ factor predictor | Same-sample target slope; two-fold crossfit target slope |

Slopes use centered sample covariance divided by predictor variance, clipped to
`[0,1]`, with zero for a constant sample predictor. Each historical pseudo-target
is predicted without its own outcomes. Factor fits use the prior study's fixed
rank, optimizer, epochs and seed; each target is excluded from its fit.

Uniform sampling, factor prediction with coefficient 1, sequential FAQ and
batch-ten FAQ are read from the completed replicate files. The factor predictor
is deterministically refit and its reconstructed coefficient-1 estimates are
checked against those files. FAQ itself is not rerun.

These are **custom finite-bank control-variate adaptations**, motivated by
[PPI++](https://arxiv.org/abs/2311.01453v2) and
[Cross-PPI](https://arxiv.org/abs/2309.16598v3), not faithful reproductions of either
paper. Crossfit here learns only a scalar coefficient on a fixed external
predictor; it does not retrain the predictor as in Cross-PPI.

## Bias and intervals

- Frozen coefficients are exactly unbiased over uniform draws. Same-sample
  fitted coefficients can introduce finite-sample bias.
- Crossfit splits **iid draw positions**, not distinct task IDs, into two fixed
  folds. Each correction uses the opposite fold's coefficient. Its conditional
  expectation equals the fixed bank mean, even if task IDs repeat between folds.
  This differs from the without-replacement pitfall in the
  [earlier mathematical audit](../faq-math-audit/README.md).
- All normal intervals use sample variance of corrected increments divided by
  draw count. They are approximate, and this variance estimate need not be
  unbiased for either fitted-coefficient method. Fold covariance matters.
  Empirical variance and mean estimated variance are retained separately.
- For fixed coefficients, an elementary Hoeffding bound uses residual support
  width `1 + lambda * range(f)`. For the plugin coefficient, Bonferroni bounds
  for the two fixed endpoints, lambda 0 and 1, cover every convex combination,
  including a data-selected one. Crossfit uses conditional bounds for the two
  folds and a union bound. These give fixed-budget coverage, not a stopping rule.
- Reused FAQ/control rigorous intervals retain the earlier fixed-lambda bound;
  this is a different valid construction from the new PPI bounds. Normal
  intervals remain unclipped; rigorous intervals intersect `[0,1]`, with empty
  intervals recorded explicitly. Point estimates are not clipped.

## Files and reproduction

[Runner](run_comparison.py) and [tests](test_comparison.py) require NumPy. Outputs
are written to a new directory, with a protocol and input/source hashes before
computation and an immutable completion record afterward. The reference study
must already exist and pass its stored checksums.

```bash
python3 -m unittest discover -s experiments/swe-ppi-comparison -p 'test_*.py'
python3 experiments/swe-ppi-comparison/run_comparison.py --output /tmp/swe-ppi-NEW
```

Each target/budget NPZ stores estimates, errors, normal and rigorous intervals,
coefficient diagnostics, distinct counts and the paired uniform draw indices.
`metrics.csv` reports each target; `aggregate.csv` distinguishes **mean target
RMSE** from pooled RMSE. Paired MSE differences and Monte Carlo standard errors
are recorded both per target and after averaging the five targets within each
repetition. Exact fixed-coefficient variance and unavailable target-oracle
coefficients are explicitly post-design diagnostics.

The main results directory is `results/2026-10-12-matched/`; `completion.json`
is required before treating it as completed evidence. Cross-sectional scaffold
and model changes, repeated-attempt uncertainty, and real execution costs are
not resolved by this replay.
