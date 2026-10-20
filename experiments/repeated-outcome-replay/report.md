# Task selection versus attempt noise — 11 October 2026

**Real repeated-outcome finding:** in this public Marin bank, most uncertainty
with one attempt per sampled task comes from which attempt is drawn. At 100
sampled tasks, the median within-task share is **92.30%**. Historical correction
reduces total variance only about **5%** in that setting, versus **68%** when
every sampled task contributes its full 128-attempt average. This illustrates
why efficiency measured on stored task averages need not carry over to fresh
single-attempt agent evaluation. These are exact conditional results for a
recorded finite bank, not estimates of true success probabilities.

## Data and target

The cached [Delphi archive](https://huggingface.co/datasets/penfever/delphi-rl-scaling-laws-6279-evals/tree/39739677eab9c8532bd9e91338b24e9e37d4e03d)
contains nine pretrained base and eight midtrained GSM8K columns sharing the
recorded protocol: temperature 0.7, top-p 1, no chat template, 4096 context and
3584 generation-token limit. Every column contains **N=1,319 task records with
M=128 completions each**. We use the recorded `c_flex` successes; no outputs are
regraded. Recorded means range 1.69–7.43%, with substantial formatting/grading
limitations. This is conventional GSM8K evaluation, not a Harbor agent bank or
a chronological checkpoint series.

Archive and member SHA256 hashes are checked against the previous audit. The
model-by-task relationship is inferred from the unshuffled source loader and
matching full gold-answer sequence; prompt/document hashes are absent. The
**unassisted within-model variance decomposition does not require cross-model
alignment**. Historical-prediction comparisons do, and retain that caveat.

Let the recorded binary outcomes for task `i` have mean `mu_i=c_i/M`. Treat all
N×M outcomes as fixed. We estimate `theta=mean_i(mu_i)` by selecting `n` tasks
uniformly without replacement, then independently selecting `r` of the M
recorded attempts without replacement inside each selected task. Counts are
sufficient for this calculation even though the flexible-correctness attempt
mask and original attempt order are not exported.

## Exact variance and historical correction

With unbiased within-task variance
`s_i²=M/(M-1)*mu_i*(1-mu_i)` and `W=mean_i(s_i²)`, total variance is

\[
\operatorname{Var}(\widehat\theta)
=\underbrace{\frac{1-n/N}{n}S^2_\mu}_{\text{task selection}}
+\underbrace{\frac{1-r/M}{nr}W}_{\text{attempt selection}}.
\]

The second term has an attempt-population correction but **no extra task
finite-population correction**. It survives a task census. This follows from
the law of total variance: variance of the conditional task-mean estimator plus
the expectation of independent within-task sampling variances.

For a frozen task predictor `f`, the difference estimator is
`mean_bank(f)+mean_sampled_tasks(observed_attempt_mean-f)`. Replace `S²_mu` by
`S²_(mu-f)`; `W` is unchanged. We compare the unassisted estimator, historical
mean prediction, and historical power tuning. Each target model is excluded
from the other 16 columns; power tuning uses nested historical pseudo-targets
only. No current target counts choose the predictor or coefficient. These are
simple prediction-assisted baselines, not adaptive FAQ/PPI++ reproduction.

Three tests enumerate all task/attempt samples on a small binary bank and
verify unbiasedness and the exact variance, including frozen correction and
census cases. No large simulation is needed.

## Results: same 100 tasks, more recorded attempts

Medians across 17 target model conditions; ratios are computed per target
before taking their median. RMSE is in percentage points.

| Recorded attempts/task | Total labels | Unassisted within-task variance share | Unassisted RMSE | Historically corrected RMSE | Corrected/unassisted variance |
|---|---:|---:|---:|---:|---:|
| 1 | 100 | 92.30% | 1.378 | 1.341 | 0.950 |
| 3 | 300 | 79.73% | 0.858 | 0.784 | 0.867 |
| 8 | 800 | 58.60% | 0.613 | 0.503 | 0.720 |
| 32 | 3,200 | 22.07% | 0.463 | 0.307 | 0.463 |
| 128 | 12,800 | 0% | 0.417 | 0.223 | 0.320 |

At one attempt/task, the within-task share ranges **87.79–94.52%** unassisted
and **94.18–98.20%** after historical power correction. Corrected variance ratios
range **0.922–0.980**; correction helps every target, but the attempt component
limits the total benefit. At 128 attempts/task the ratio ranges **0.239–0.741**.
The shrinking within-task term here describes sampling a finite set of 128
recorded attempts; it is not proof that 128 new attempts reveal true probabilities.

At a **full 1,319-task census**, median standard errors remain **0.366, 0.209,
0.126, and 0.056 percentage points** for r=1,3,8,32. Historical task prediction
cannot reduce this remaining within-task component. Only observing all 128
recorded attempts per task makes uncertainty about this particular recorded
bank zero.

## Equal total attempt budget

For `B=nr`, exact variance can be rearranged as

\[
\frac{S^2_{\mu-f}-W/M}{n}+\frac W B-\frac{S^2_{\mu-f}}N.
\]

The sign of `S²_(mu-f)-W/M` decides the distinct-task versus repeat tradeoff at
fixed B for this estimator. It is **positive in all 17 models for all three
methods tested**. Thus, within the feasible design grid, spending the same
number of recorded labels on more distinct tasks reduces variance here.

For example, with B=384 and historical power correction:

| Distinct tasks | Attempts/task | Median exact RMSE, points |
|---:|---:|---:|
| 384 | 1 | 0.683 |
| 128 | 3 | 0.692 |
| 48 | 8 | 0.730 |
| 12 | 32 | 0.906 |
| 3 | 128 | 1.340 |

This preference is **not universal for a finite recorded bank**. If all recorded
task means equal 1/2, then `S²_mu=0` while `W>0`, so the coefficient is negative:
repeats can be better at the same budget because they exhaust within-task
recorded populations. An exact unit test includes this counterexample.

For genuinely fresh, conditionally independent attempts with true task
probabilities `p_i`, the analogous variance has task term
`(1-n/N)S²_(p-f)/n` and attempt term `mean_i[p_i(1-p_i)]/(nr)`, with **no finite
M correction**. At fixed B and equal per-attempt cost, more distinct tasks then
weakly improves this estimator's task component until a census. The true `p_i`
and fresh-attempt variance are unknown here: substituting `c_i/128` would be a
modeling assumption, not an observed fact.

No monetary costs, task startup costs, or attempt correlations across actual
agent runs are modeled. Such costs/correlations can change practical allocation.
The practical implication is to report the evaluation unit explicitly—task
average, stored attempt, or new attempt—and include repeated-outcome uncertainty
before translating task-selection gains into a live agent saving claim.
