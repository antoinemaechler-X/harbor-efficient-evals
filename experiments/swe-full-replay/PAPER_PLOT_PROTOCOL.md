# FAQ paper plotting and initialization protocol

Audited **11 October 2026 Pacific / 12 October UTC**, from the locally pinned
[official repository, commit `10f05caa`](https://github.com/skbwu/efficiently-evaluating-llms/tree/10f05caa56ee553f2a3e31195a7313e13922a71b).
This is a source/protocol audit, not a rerun of the paper. No embeddings, paid
inference, or additional datasets were requested for this audit.

## What the released figures actually measure

Let `w[m,r,B]` be the **full** interval width for target model `m`, simulation
seed `r`, and budget `B`. The FAQ runner first averages across all target models:

```
W[r,B] = mean_m w[m,r,B]
C[r,B] = mean_m 1{interval[m,r,B] contains fixed target-bank mean[m]}
E[r,B] = (W_uniform[r,B] / W_method[r,B])²
```

`cleaning_results.py` then averages `E`, `C`, and `W` across **100 seeds**, and
reports sample standard deviation divided by `sqrt(100)`. Main Text Figures,
cell 3, plots **effective sample size `B × mean_r E[r,B]`**, with **±1 Monte Carlo
standard error**, above a coverage panel with a nominal 0.95 reference line.
It does not plot RMSE ratios, guaranteed task-count savings, or 95% error bars.
Average the widths over models **before** squaring the within-seed ratio; neither
the average of per-model ratios nor a ratio after averaging seeds is identical.

| Detail | Released implementation | Consequence for our report |
|---|---|---|
| Budgets | `floor(N × p)`, `p = .025,.05,...,.25` | Use our declared absolute budgets; show percentages separately |
| FAQ labels | Exactly `B` draws **with replacement**, reusing saved binary outcomes | Count draws and distinct tasks separately |
| Paper “Uniform” baseline | Independent Bernoulli inclusion, `π=B/N`, over all tasks; zero-predictor Horvitz–Thompson estimate | It has expected budget `B`, random actual labels, and is not our fixed-`B` uniform sample mean |
| Historical baseline | Uniform/uncertainty policies, zero/historical-mean predictors, mixing grid | Paper selects the lowest **test** mean-width baseline post hoc, explicitly as a strong comparator |
| FAQ interval | Normal interval using the full Eq. 9 variance expression, negative estimate clamped to zero | Approximate finite-sample coverage must be shown beside efficiency |
| Boundary handling | FAQ uses `max(upper,0)`, `min(lower,1)`; baseline uses ordinary `[0,1]` clipping | Their boundary policies differ; do not silently call our consistent policy an exact reproduction |
| Per-model coverage plot | Main notebook cell 8: Gaussian rolling window of 501 models; band is ±1 local **SD**, not SE | With five targets, show their actual points/heatmap; no analogous smoothing |

The uniform baseline distinction is substantive: its estimator is
`sum_i ξ_i y_i / (Nπ)`, not the mean of the selected labels. Our fixed-budget
comparison should retain a matched fixed-draw uniform baseline and label its
ratio **“paper-style width-based ESS proxy, matched fixed-draw baseline.”** Do
not compare its numeric multipliers directly with the paper's published ones.
Keep uniform-without-replacement/FPC baselines in a separate clearly marked
comparison when included.

Sources: [FAQ final runner](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/faq_final.py),
[baseline runner](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/baselines_all.py),
[aggregation/selection](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/cleaning_results.py),
[main notebook](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/Main%20Text%20Figures.ipynb).

## Initialization, tuning, and the meaning of cold start

Ordinary FAQ initializes a new model factor at **`μ₀ = mean(U_history)`** and
**`Σ₀ = cov(U_history)`**; the question factors `V` remain fixed while the new
model factor and covariance update from queried labels. There is no initial
target-specific calibration fit in `faq_final.py`.

The published factor fitting uses a logistic low-rank model, 2,000 AdamW epochs,
learning rate `.01`, and initialization seed `858`. Factor cross-validation
uses five folds of **entries** within the first 80% of historical model rows;
candidate ranks are `{8,16,32,64}` and penalties range from `10` to `1e-5`.
`analyzing_factor_models.py` chooses the smallest rank/largest penalty whose
mean validation accuracy clears a one-standard-error cutoff. Fully observed
settings select rank 64 and penalty `.1` in the saved logs. This differs from
our predeclared rank-2 fit to only 14 historical conditions.

FAQ policy parameters are then validated on the last 20% of historical rows,
with five simulation seeds per setting and budget. The grid is
`β₀∈{.25,.5,.75,1}`, `ρ,γ∈{0,.05,.25,.5,.75}`, and
`τ∈{.05,.25,.5,.75}`. Selection minimizes mean interval width; coverage is not
a selection constraint. Final factors refit all historical rows before testing
later models. The data aggregators sort models by date and split them in half
into historical `M1` and later `M2`. Our leave-condition-out history is a
cross-sectional adaptation, not the same chronology.

The paper's **new-benchmark cold start** is different from a new model's prior:

1. Fit rank-8 factors to historical MMLU-Pro outcomes with penalty `1.0`.
2. Embed question texts using `text-embedding-3-large` (3,072 dimensions).
3. For each GPQA question, take its eight nearest MMLU-Pro embeddings and form
   a cosine-similarity-weighted average of their fitted question factors.
4. Transfer the historical model factors unchanged. FAQ uses no historical
   GPQA outcomes for that transfer; the competing baselines receive 0.1% of
   GPQA historical entries. New model initialization is still mean/covariance
   of transferred historical factors.

These steps are visible in cold-start notebooks 1–3. A **ten-label uniform
warm-up** or **fourfold prior covariance** on our already observed SWE task bank
is a *target-model initialization/adaptation ablation*, not a reproduction of
that new-benchmark embedding transfer. The cold-start policy-validation notebook
does simulate queries against full GPQA labels for historical validation models;
zero GPQA labels in the transferred factor fit is not zero labels anywhere in
the experimental workflow. No embedding calls are needed here.

Sources: [factor selection](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/analyzing_factor_models.py),
[validation](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/faq_val.py),
[cold-start factor transfer](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/cold_start/3.%20Cold-Start%20Initializing%20Factor%20Model%20for%20GPQA%20%28All%29.ipynb).
The pinned workflow also contains apparent execution issues (for example,
`factor_models_cv.py` adds integer 1 to a list in its settings count). This audit
uses source definitions and saved logs; it does not certify that every upstream
script runs unmodified.

## Fixed SWE evaluation suite

Use exactly these five targets, already selected by the latest submission names
within the declared-single-attempt cohort:

| Target condition | Recorded bank score |
|---|---:|
| `20241121_autocoderover-v2.0-claude-3-5-sonnet-20241022` | 24.891% |
| `20250131_amazon-q-developer-agent-20241202-dev` | 29.991% |
| `20250227_sweagent-claude-3-7-20250219` | 33.827% |
| `20250605_atlassian-rovo-dev` | 41.979% |
| `20251219_sonar-foundation-agent_claude-opus-4-5` | 52.616% |

Every method uses the same **2,294 tasks**, **14 other historical conditions per
target**, rank-2 historical fit, budgets **20/50/100/200/400**, and **200 paired
randomizations**. Those budgets correspond to **0.87/2.18/4.36/8.72/17.44%** of
the bank. Each target is excluded from its own factors/prior, but other targets
can be historical peers. This is valid leave-condition-out evaluation, not
earlier-only deployment. The scores above are diagnostic truths, never inputs
to policy or initializer selection.

The suite has already been inspected in earlier replay, so call it a **fixed
exploratory regression suite**, not untouched confirmatory testing. Hold all
settings fixed across its five targets; do not choose each target's best method
after inspection. Explicitly charge a ten-label warm-up to the total budget,
and include its valid estimator contributions. Batched selection must retain
the pre-feedback predictions and selection probabilities that generated every
label. Scheduled governors may change within a batch without using its labels.

If initializer selection is subsequently needed, use only the **ten non-target
historical conditions** as pseudo-target validation cases, with each pseudo-target
removed from its own fit. Freeze a small candidate list before replay and select
by a stated validation error objective, not the five final target outcomes or
smallest estimated CI width. Refitting each final target's factors on its other
14 conditions preserves the current comparison's history size, but remains
cross-sectional. A genuinely prospective claim requires a later untouched
submission and only earlier histories. The current warm-up/covariance choices
are declared sensitivities; this note does not claim they were validated winners.

## Figures and stored metrics

1. **Error versus draws (implemented):** mean of target-specific RMSEs in
   percentage points, `100×mean_m sqrt(mean_r(error²))`, preserving the earlier
   report convention. The saved table additionally records equal-target pooled
   RMSE, `100×sqrt(mean_m mean_r(error²))`. Do not silently interchange them.
   Plot uniform, frozen prediction, sequential FAQ, batch 10 and initialization
   variants; bands use delta-method Monte Carlo SE conditional on these targets.
2. **Paper-style efficiency plus coverage (implemented):** plot `mean_r E` over draws,
   with ±1 Monte Carlo SE, and the same methods' coverage beneath it. Separate
   Eq. 9 and increment-variance interval panels or explicitly select one for
   the main figure and show the other as a sensitivity. Show the 95% line and
   all observed failures; do not truncate the coverage axis to hide them.
   This is the dimensionless width-efficiency multiplier; multiplying by B would
   give the paper-style effective-sample-size scale. The report labels the
   multiplier explicitly and pairs it with Eq. 9 coverage.
3. **Width and target heterogeneity:** full-width curves plus five-target
   coverage/error points at a declared representative budget. No 501-model
   smoother is meaningful for this suite.
4. **Batching mechanics:** report distinct tasks, feedback rounds, and measured
   local CPU time separately. Ten-label batches do not establish tenfold speedup
   when scheduled selection calculations still execute within the batch.

Retain arrays keyed by `(target, method, budget, repetition)` for estimate,
truth, Eq. 9/increment interval bounds or half-widths, raw Eq. 9 variance, and
distinct task count. This permits the paper's aggregation order and paired
uncertainty calculations. Monte Carlo bars describe simulation uncertainty on
these five fixed targets, not uncertainty over a population of future models.
Record negative/clamped variance frequency; report undefined zero-width ratios
explicitly rather than substituting a small epsilon. Width-based ESS can be
misleading when intervals undercover and is neither a finite-bank FPC sample
size equivalence nor measured dollars saved.
