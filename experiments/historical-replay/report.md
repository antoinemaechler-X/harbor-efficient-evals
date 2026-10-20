# Real-label historical prediction replay — 11 October 2026

**Completed offline result:** historical outcomes contain substantial predictive
signal in two public banks. A frozen residual-corrected estimator reduces exact
randomization variance for every held-out target tested. Aggressive historical
allocation can erase that gain under shift, and ordinary normal intervals can
severely undercover even after observing 80% of a bank. These are results on
saved real outcomes, not measured live agent savings. A final exact joint-region
baseline gives a modest guaranteed-coverage width improvement at the same
100-label budget on eight of eleven SWE targets; average width falls about 5.2%.

## Sources, identities, and exclusions

The primary bank is **500 SWE-bench Verified task IDs × 11 model conditions**
from the official SWE-bench repository, at commit
`40f164d5b8f1d249bf95a6df8b74b577fd8e519d`. The selection rule was all directories
containing `_mini-v2.0.0_` at that commit. It found 13 candidates before looking
at estimator performance. Accepted submissions are dated 17 February 2026,
declare mini-SWE-agent 2.0.0 and one attempt, have the same 500 task IDs, and their
boolean `resolved` means agree with their published aggregate scores.
[Official protocol](https://www.swebench.com/verified) ·
[pinned source tree](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified).

Two candidates fail source-quality checks:

- GPT-5.2-Codex supplies metadata but no `per_instance_details.json` at this revision.
- Gemini-3-Pro supplies 500 `resolved=false` labels while metadata reports 69.6%.
  The conflicting source is preserved and excluded; no successful task is inferred.

The [download manifest](results/swe_download_manifest.json) pins every URL/hash
and the [source audit](results/swe_source_audit.json) records all candidates.
Only **647,261 bytes** of outcome and metadata files were downloaded; no
trajectories. Two Gemini-3-Flash tasks report zero cost with nonzero call counts;
these are retained and flagged. The compact label schema does not distinguish
infrastructure failures, budget exits, and graded failures. Same task IDs,
scaffold version, and the official common-configuration policy are stronger
evidence than arbitrary leaderboard pooling, but this audit does not reverify
every task container, endpoint configuration, or grader artifact.

The secondary bank is the existing **1,319-question × five-arm Marin Delphi
Stage-E GSM8K** matrix. It joins by document hash and uses `flexible-extract`
exact match. Strict and flexible filter rows share completions; they are not
independent attempts. The arms are one SFT baseline and four RL variants, not
successive checkpoints. [Pinned release](https://huggingface.co/datasets/laion/delphi-1e23-25b-stageE-rl-eval-artifacts/tree/4aa209d9f86fd653ce8bc03fa5b1047c02f88bd3).

## Estimand and frozen design

For one target model let `y_i` be its stored score on task `i`; the target is the
fixed finite-bank mean `theta = mean_bank(y)`. All target labels are excluded
from history. The additional SWE provider-held-out scenario excludes every
same-provider column too. Neither split is a chronological checkpoint study.

The predictor `f_i` is the historical models' mean task outcome. With `n` tasks
sampled uniformly without replacement from `N`, the estimator and exact variance are

\[
\widehat\theta_\lambda=\lambda\bar f_N+
  \frac1n\sum_{i\in S}(y_i-\lambda f_i),\qquad
\operatorname{Var}_S(\widehat\theta_\lambda)
  =\frac{1-n/N}{n}S^2_{y-\lambda f}.
\]

The variance uses the actual finite-population correction and `ddof=1`. The
estimator is unbiased even for a shifted predictor. Full target labels are used
only afterward for exact variance and replay errors; a deployed policy would
not know that variance in advance.

Seven methods compare uniform sampling (`lambda=0`), unit difference correction
(`lambda=1`), historically power-tuned correction, five historical difficulty
strata with proportional allocation (with/without correction), historical
Neyman allocation, and guarded Neyman allocation. Within every stratum sampling
is uniform without replacement; correction weights by population stratum size.

Power tuning uses nested historical pseudo-targets: predict each historical
column from the others, then clip the pooled within-column covariance/variance
ratio to `[0,1]`. No target labels or target costs tune it. This is a classical
control-variate/prediction-assisted baseline related to mean-estimation PPI,
**not adaptive FAQ, PPI++, or cross-PPI reproduction**. Strata sort historical
difficulty with stable task-ID tie breaks. Neyman uses historical residual
variance, regularized at `1e-4`, with two labels minimum per stratum. The guarded
version additionally reserves half the proportional allocation, rounded down.
It was added after the initial negative result: an exploratory repair, not an
independently validated policy.

Budgets: 20, 50, 100, 200, 400, full bank. Each target/design uses 2,000 subsamples
with seed `20261011`; related methods share permutations. Five tests enumerate
small populations to verify unbiasedness and exact SRS/stratified variance, and
check census uncertainty, provider exclusion, and allocation constraints.

## Results at 100 observed tasks

Each ratio is exact for the saved population; table entries are medians across
targets. [Per-target results](results/2026-10-11-guarded/replay.csv).

| Method | SWE, leave model out | SWE, leave provider out | Marin GSM8K |
|---|---:|---:|---:|
| Uniform | 1.000 | 1.000 | 1.000 |
| Unit difference correction | 0.349 | 0.364 | 0.182 |
| Historical power correction | 0.350 | 0.363 | 0.182 |
| Proportional historical strata | 0.385 | 0.405 | 0.292 |
| Proportional strata + correction | 0.340 | 0.359 | 0.181 |
| Historical Neyman + correction | 0.641 | 0.694 | 0.575 |
| Guarded Neyman + correction | 0.288 | 0.288 | 0.146 |

Power tuning adds little over a unit coefficient here: historical coefficients
are about 0.94–0.95. Corrected SRS ratios range **0.275–0.590** on SWE and
**0.307–0.590** with providers held out, beneficial for every target. Marin
ranges **0.171–0.206**, but its closely related five arms provide limited evidence.

For a **post-hoc variance equivalent**, solve
`m = ceil(N*r*n/(N-n+r*n))`, where `r` is residual/label variance. Against uniform
`n=100`, corrected SRS requires a median **41 tasks** on SWE (range 33–65),
**42** with providers held out (36–65), and **20** on Marin (19–22). These are
stored-bank variance equivalents, not prospective sample-size prescriptions,
CI-width savings, or deployment savings. They exclude bank acquisition,
stochastic reruns, container startup, and unused concurrent work.

Naive prediction without correction badly biases the weakest SWE target:
history predicts **72.78%** against GPT-5-mini's **56.2%**, a **16.58 point** error.

## Negative result: historical certainty can mislead

For GPT-5-mini at `n=100`, Neyman allocates `[25,48,23,2,2]` across five 100-task
strata. The final two strata are unanimously solved by historical models, yet
the target fails **15 and 20 tasks** there. Their historical residual variance
is zero before regularization. Two observations in each yields target variance
**3.062 times** uniform and nominal normal-interval coverage **50.45%**.

Guarding gives `[21,40,19,10,10]`, variance ratio **0.760**, and empirical coverage
**92.65%**. It still loses to corrected SRS for this target (variance ratio
**0.590**, coverage **94.9%**). Exploration helps; it does not prove coverage or
dominance under arbitrary shifts.

Count efficiency also differs from money. At `n=100`, unguarded Neyman spends a
mean **24.3%** of each SWE run's historical full cost, versus **20%** for
uniform/proportional designs; guarded allocation spends **22.5%**. It favors
uncertain tasks that tend to be expensive. These are submitted-run cost replays,
not current prices or new invoices.

## Intervals: lower variance does not guarantee confidence

Normal intervals use observed residual sample variance and finite-population
correction. At `n=100`, corrected SRS averages **94.56%** empirical coverage on
SWE and **94.62%** on Marin, with mean half-widths **4.76** and **3.61 percentage
points**. Uniform half-widths are **7.86** and **8.53 points**. At 2,000 draws,
Monte Carlo standard error near 95% is about **0.49 percentage points per target**;
the targets are not independent draws from a population of models.

Large sample fractions do not fix rare residuals. At `n=400/500`, guarded
Neyman for Claude-4.5-Sonnet observes three strata completely and half of two
historically unanimous strata. Its normal interval covers only **48.45%** of
replays, despite exact RMSE of 0.2 percentage points. An unsampled rare
disagreement can leave the estimated residual variance at zero.

Two conservative comparators clarify the gap:

- **Serfling:** use residual range `1+lambda*(max_h f-min_h f)` and correction
  `rho_h=1-(n_h-1)/N_h`, with a union bound across strata. This has a fixed-budget
  finite-sample guarantee but corrected SRS's mean half-width at `n=100` is
  **23.65 points** on SWE, versus **12.16** for uniform. It does not certify the
  variance-equivalent savings. [Concentration reference](https://arxiv.org/abs/1309.4029).
- **Exact binary inversion:** reuse the repository's hypergeometric interval on
  raw binary labels, Bonferroni-combining fixed strata. At `n=100`, uniform mean
  **full width is 16.28 points**, proportional strata **30.55**, guarded Neyman
  **34.41**. The stratified intervals cover all 2,000 draws for every target,
  but their conservatism loses the potential efficiency. At `n=400`, guarded
  Neyman's mean width is **3.93 points**, versus uniform **3.96**. For the Sonnet
  failure above, exact guarded coverage is **100%** with mean width **2.99 points**.
  [Exact results](results/2026-10-11-exact/exact_intervals.csv).

These are fixed-budget statements. They do not authorize stopping when width
first becomes small. A production FAQ integration needs the appropriate
sequential validity, treatment of rare residuals, and batch decision timing.
This motivates examining the actual FAQ guarantee and finite-bank extension;
it is not a counterexample to a correctly stated asymptotic theorem.

### Fewer strata do not close the exact-interval gap

Completed **11 October 2026 Pacific / 12 October UTC**. A focused follow-up
prespecified `H=2,3,5` equal-sized strata sorted by the held-out model's historical
mean prediction, with stable task-ID ordering for ties. It compared proportional
allocation and the existing historical residual Neyman allocation with a half
proportional floor, at exactly 100 labels. Each of the 11 SWE and five Marin
targets was omitted from every partition and allocation calculation. Shared
random task keys paired 2,000 sampling repetitions across all seven designs for
each target; seed `20261011`. All labels and code were already local.

For stratum `h`, invert the two hypergeometric tails at error level `0.05/H` to
obtain success-count bounds `[L_h,U_h]`. The reported bank-mean interval is
`[sum_h L_h / N, sum_h U_h / N]`. Bonferroni provides **at least 95% coverage for
each prespecified fixed-budget design**, conditional on its historical partition
and uniform-within-stratum sampling. This is neither simultaneous coverage
across all reported designs/models nor an optional-stopping guarantee. The
interval uses raw binary counts; it is not a prediction-powered interval.

Mean **full widths in percentage points** across target models:

| Sampling design | SWE, 500 tasks | Marin, 1,319 tasks |
|---|---:|---:|
| Exact uniform | 16.276 | 17.711 |
| Two strata, proportional | 20.067 | 20.331 |
| Three strata, proportional | 23.036 | 20.426 |
| Five strata, proportional | 30.550 | 29.954 |
| Two strata, guarded Neyman | 20.868 | 21.314 |
| Three strata, guarded Neyman | 24.641 | 23.925 |
| Five strata, guarded Neyman | 34.413 | 39.848 |

Reducing from five to two proportional strata removes much conservatism, but
**every tested Bonferroni stratified design remains wider than exact uniform on all 16 targets**.
Two-stratum proportional median width ratios are **1.234** on SWE and **1.151**
on Marin. Its paired width excess is 2.14–6.02 points on SWE and 2.05–3.09 on
Marin; the largest per-target Monte Carlo standard error of that difference is
only 0.036 points. Mean empirical coverage is 99.53% and 99.55%, respectively,
versus 96.10% and 96.48% for exact uniform. These high coverages reflect
conservatism, not extra required confidence. The targets share data/history and
must not be treated as independent draws of future model performance.

The prespecified follow-up was to check 50 and 200 labels with an independent
seed if two strata achieved a median width ratio below one in either bank.
That condition failed, so no additional budget search was run. This negative
result concerns this exact rectangular/Bonferroni construction and these fixed
partitions, not all exact stratified intervals; it establishes no globally
optimal width. It strengthens the case for improving uncertainty calculations
before claiming guaranteed-interval savings from the much larger variance gains.

[Per-target paired results](results/2026-10-11-exact-partitions/exact_partitions.csv),
[summary](results/2026-10-11-exact-partitions/summary.csv), and
[immutable run manifest](results/2026-10-11-exact-partitions/manifest.json).
Three added tests exhaustively check joint two-stratum coverage on a small bank,
census/unequal-size weighting, and compatibility with the existing historical
partition/allocation policy. All ten historical-replay tests pass.

### Joint exact inversion recovers a modest useful gain

A distinct **11 October** follow-up changes the interval construction, preserving
the same historical two-stratum design: 50 uniform draws without replacement
from each 250-task SWE stratum. The partition is frozen from the other ten
models' scores, before accessing target labels. This is the standard Neyman
confidence-region construction with likelihood-ratio ordering, not a new
statistical method or FAQ reproduction.

For each candidate population-success pair `(K1,K2)` in `{0,...,250}²`, enumerate
all observed-count pairs `(x1,x2)` in `{0,...,50}²`. Order observations by
`P_K1(x1) P_K2(x2) / sup_A,B P_A(x1) P_B(x2)`. Reject low-ratio outcomes whose
combined probability under that candidate is at most 0.05; accept the whole
boundary tie. Inverting these acceptance regions yields a joint region covering
the true pair with probability at least 95%. Project onto `K1+K2` and take the
interval hull, then divide by 500. Projection can only increase coverage. The
denominator factorizes into two univariate maxima, so the 51×51 interval lookup
table is shared by all targets and never fitted to target outcomes.

The implementation uses log-gamma PMFs/log likelihood ratios, accepts numerical
near-ties conservatively, and leaves a `1e-10` rejection-probability guard.
All **63,001 candidate nulls** were then checked with independently computed
integer-combination PMFs converted to double precision. Minimum confidence-region
coverage was **95.0000306%** and minimum projected-interval coverage **95.0216703%**;
maximum PMF discrepancy was `3.12e-14`. Table construction plus exhaustive audit
took **4.59 seconds** locally. This is an exact statistical construction with a
numerically audited implementation, not a symbolic exact-arithmetic certificate
for the full grid. Tiny-bank tests independently invert rational `Fraction`
PMFs and check census, label-complement, and stratum-swap behavior; all twelve
historical-replay tests pass.

The initial comparison uses the identical 2,000 task-key randomizations as the
preceding study: all 22 SRS/Bonferroni rows reproduce their prior values. A
separate immutable supplement removes Monte Carlo noise entirely by summing
each interval's width and coverage over the exact hypergeometric observation
law of every target. True `K1,K2` enter only this diagnostic expectation, never
the design or the interval table. These **exact expectations** are the primary
numbers below:

| Method, 100 labels | Mean expected full width | Mean exact target coverage | Narrower than SRS |
|---|---:|---:|---:|
| Exact uniform | 16.281 points | 96.311% | — |
| Two-stratum Bonferroni | 20.059 points | 99.560% | 0/11 |
| Two-stratum joint likelihood ratio | **15.435 points** | **97.921%** | **8/11** |

Joint inversion reduces average expected width by **5.20%** relative to SRS.
The median target width ratio is **0.966**, ranging **0.850–1.018**. It gives the
largest improvement for Claude-4.5-Opus and is slightly wider for GPT-5-mini,
GPT-5.2, and Claude-4.6-Opus. Minimum exact coverage among these 11 target banks
is **96.095%**. Both sampling designs give every task inclusion probability
0.2, so their expected recorded label counts and historical dollar costs are
equal; their realized costs need not match.

This is useful finite-bank uncertainty progress, but much smaller than the
residual-variance gain. It does not imply uniform dominance, globally shortest
intervals, equivalent guarantees for prediction correction, or saved live
agent costs. The fixed-budget guarantee applies to each prespecified design;
it does not license optional stopping or selecting the narrowest interval after
observing outcomes. No additional budgets or Marin variants were searched.

[Paired replay and table](results/2026-10-11-joint-exact/),
[all-candidate audit](results/2026-10-11-joint-exact/validation.json), and
[exact expected widths and coverage](results/2026-10-11-joint-exact-expectations/exact-expectations.csv).

## Other cached candidates

OpenThoughts' 18-model bank remains limited by scoring semantics, not access.
On 87 common task names, leaving unscored attempts unknown in `[0,1]` gives
equal-task mean bounds **52.9–71.3 percentage points wide**. Every pair overlaps.
Numeric-only means silently change the estimand; timeouts require a declared
scoring policy. [Bounds and categories](results/openthoughts_partial_identification.json).

The cached full Delphi archive contains **17 GSM8K columns** with matching
recorded protocol: nine bases, eight midtrained endpoints, 1,319 items each,
128 completions/item, temperature 0.7, top-p 1, no chat template, 4096 context,
3584 generation limit. Every gold sequence agrees with the separately cached
Stage-E `doc_id` ordering, and the archived driver loads unshuffled GSM8K test
data. Prompt/doc hashes are absent in these count files, so identity is inferred
from loader/order rather than fully established by hashes. Flexible counts
reproduce aggregates. This is a useful next candidate, not binary single-attempt
data, full traces, or a same-run checkpoint series; it is not pooled into this
replay. [Audit and hashes](results/delphi_pass128_feasibility.json).

## Practical next step

Use public SWE outcomes for implementation tests and retrospective comparisons,
with corrected uniform sampling as a strong baseline. Seek Luke's chronological
Harbor outcomes for the intended later-checkpoint study. Prioritize source
reconciliation, task revisions, valid uncertainty under rare residuals,
exploration floors, and historical cost prediction before claiming adaptive
allocation savings.

Initial negative results remain in `results/2026-10-11/`; guarded results are
separate in `results/2026-10-11-guarded/`. No paid work or collaborator messages
were sent.

An independently implemented pilot sensitivity completed while the separate
[two-stage audit](../faq-math-audit/README.md) was being developed. It spends
10/20/40 of 100 labels fitting a clipped target-specific slope, accounts for the
pilot sum exactly, then corrects only the remaining bank. Exact enumeration
confirms conditional unbiasedness and unbiased conditional variance estimation.
Its Monte Carlo MSE is higher than frozen historical tuning for every SWE and
Marin target tested. The [saved sensitivity](results/2026-10-11-pilot-power/pilot_power.csv)
is retained as supporting evidence; the two-stage audit covers safe pilot
recycling more fully. Neither is cross-PPI reproduction.
