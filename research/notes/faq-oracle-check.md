# Private technical question: FAQ's oracle policy and repeated labels

**Status:** an interpretation-sensitive mathematical check to discuss with Skyler, not a public criticism or a claim that FAQ's central estimator is invalid. No message has been sent. The user has worked with Skyler on sampling without replacement; that extension may use a different setup from the published with-replacement oracle result.

Source: [FAQ v3](https://arxiv.org/abs/2601.20251v3), Section 3.3 / Theorem 3.2 and Appendix A.5. The main design-based unbiasedness result in Theorem 3.1 is a separate statement.

## The ambiguity

The oracle setup draws independent Bernoulli bank labels \(z_j\) with probabilities \(p_j\), gives the oracle the true probabilities, and targets \(\theta^*=N^{-1}\sum_jp_j\). The theorem states that the optimal sequential sampling policy is the constant rule proportional to \(\sqrt{p_j(1-p_j)}\). The proof uses a zero conditional residual expectation given the sampling history.

Under a literal **fixed label bank reused on repeated queries**, once question j has been observed, its label is in the history. Consequently

\[
\mathbb E[z_j-p_j\mid\mathcal F_{t-1},I_t=j]=z_j-p_j
\]

for an already observed j; it is not generally zero. Under **fresh independent Bernoulli outcomes for every query**, the zero conditional expectation does hold. The inspected simulation code gathers labels from a fixed response matrix, so distinguishing these interpretations is operationally relevant.

## An exact two-question example

Take N=2, two queries, and \(p=(0.1,0.8)\). The oracle predictor remains p throughout. Both strategies use the same first-round probabilities \(q_1=(3/7,4/7)\).

- Constant strategy: use q1 again.
- Adaptive strategy: after observing index i and label z_i, set its residual second moment to \((z_i-p_i)^2\); leave the unseen coordinate at \(p_j(1-p_j)\). Select round two proportionally to the square roots of these moments.

This adaptive rule uses only known p and the observed past label, has positive support, and retains the same estimator form. Exact enumeration gives:

| Label interpretation | Constant policy variance | Adaptive policy variance | Mean of either estimate |
|---|---:|---:|---:|
| Fixed bank; duplicates reuse labels | .0925000 | .0882143 | .45 |
| Fresh independent outcome on each query | .0612500 | .0676786 | .45 |

Variances are about the oracle target \(\theta^*=.45\), integrating both label and sampling randomness. Under the fixed-bank interpretation, the cross moment of the two normalized residual corrections is .0625 rather than zero. Subtracting the bank-mean variance .0625 from the total variances also shows the improvement in expected conditional sampling variance.

Reproduction: [faq_oracle_check.py](../../experiments/statistical-audits/faq_oracle_check.py), with [JSON results](../../experiments/statistical-audits/results/faq_oracle_check.json). This enumerates all labels and both sampled indices; it is not a Monte Carlo fluctuation. The script also verifies probability mass and expected estimates numerically.

## Interpretation and next step

The example appears to contradict unrestricted adaptive optimality under the fixed-reused-label interpretation. It does not dispute fixed-budget importance-corrected unbiasedness. A constant square-root rule can still be optimal in a nonadaptive policy class, or under fresh-per-query labels. The oracle's knowledge of p is not itself a criticism: the paper explicitly restricts attention to a given estimator family even though p would make the target known.

The useful discussion with Skyler is precise: *which label semantics and policy class does the oracle theorem intend, and does the conditioning argument require an additional restriction?* Read the intended assumptions with him before drawing a stronger conclusion or making this part of a project pitch. Regardless of resolution, it illustrates why cached deterministic labels and stochastic agent reruns should not be silently interchanged.
