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

## Follow-up: finite-bank implementation audit, 11 October 2026

The checks below concern implementation choices and small-sample behavior, independently of the oracle-policy question above. They are local mathematical derivations and exact enumerations, **not a reproduction of trained FAQ, a claim of benchmark savings, or a new without-replacement contribution**. The user's existing work with Skyler remains prior work to consult. Primary PDFs and pinned source hashes are in the [source register](../sources/faq-ppi-exploration-2026-10-11.json); code, fully specified artificial banks, and exact outputs are in the [math audit](../../experiments/faq-math-audit/README.md).

### 1. Batching preserves the correction when predictions are frozen in time

For fixed labels \(y_1,\ldots,y_N\), define \(\theta=N^{-1}\sum_jy_j\). Let \(m_{t,j}\) and positive \(q_{t,j}\) be chosen before draw \(I_t\), using only information available then. Write

\[
\phi_t=\bar m_t+\frac{y_{I_t}-m_{t,I_t}}{Nq_{t,I_t}},\qquad
\widehat\theta_B=B^{-1}\sum_{t=1}^B\phi_t.
\]

Conditioning on past information immediately gives

\[
E[\phi_t\mid\mathcal F_{t-1}]
=\bar m_t+N^{-1}\sum_j(y_j-m_{t,j})=\theta.
\]

Thus a whole batch can use the same frozen predictor and proposal. The tradeoff is delayed learning, not loss of this identity. Batch size one, an intermediate batch, and a completely precomputed schedule are legitimate choices. Freeze the *prediction mean, selected prediction, and actual draw probability* with every assignment. Never recompute old corrections using a predictor fitted to the newly observed outcomes. All prespecified draws must remain represented, even when several refer to the same cached label.

Our exact three-item, four-draw illustration has variance .017254 with updates every draw, .027764 with batches of two, and .049345 with no update. All three expectations equal 1/3. These values demonstrate that batching *can* trade statistical efficiency for parallelism; they do not measure this tradeoff for Harbor.

A separate exact leakage example shows why the timing matters. With four labels \((1,0,0,0)\), initial predictions all .8, and two uniform draws, fitting a memorizing predictor to those two outcomes and retroactively recomputing the corrections makes every sampled residual zero. The estimate then averages .559375 although the true score is .25. The correctly frozen estimate averages .25. Cross-fitting requires an explicit design, not simply a promise that the model was trained "during evaluation."

### 2. A simpler variance diagnostic is exactly unbiased in expectation

For fixed \(B>1\), the sample variance of the **actual corrected increments** has a useful property, including under adaptive predictable proposals:

\[
\widehat V_{\rm inc}
=\frac{1}{B(B-1)}\sum_{t=1}^B(\phi_t-\widehat\theta_B)^2,
\qquad E[\widehat V_{\rm inc}]=\operatorname{Var}(\widehat\theta_B).
\]

Proof: let \(\Delta_t=\phi_t-\theta\). For \(s<t\),
\(E[\Delta_s\Delta_t]=E[\Delta_sE(\Delta_t\mid\mathcal F_{t-1})]=0\).
Therefore \(\operatorname{Var}(\widehat\theta_B)=B^{-2}\sum_tE\Delta_t^2\), and

\[
E\sum_t(\phi_t-\widehat\theta_B)^2
=\sum_tE\Delta_t^2-BE(\widehat\theta_B-\theta)^2
=\frac{B-1}{B}\sum_tE\Delta_t^2.
\]

Finite second moments and a fixed draw count are sufficient for this identity. It does **not** establish normality, conditional coverage for the realized history, or validity after outcome-dependent stopping. It also does not apply to ordinary sample variance of raw labels under unequal proposals. Exact enumeration verifies the identity to numerical precision in all three batching cases.

For comparison, FAQ's published Eq. 9 is an asymptotically consistent estimator, not an exactly unbiased finite-budget estimator. With frozen \(m,q\), define \(R=(y_I-m_I)/(Nq_I)\), \(A=y_I/(Nq_I)\), and \(I\sim q\). Eq. 9 simplifies to

\[
\widehat\sigma^2_{\rm Eq9}=\overline{R^2}-(\bar A-\bar m)^2,
\quad
E\widehat\sigma^2_{\rm Eq9}=\operatorname{Var}(R)-\operatorname{Var}(A)/B.
\]

It can be negative, and the inspected code clamps it to zero. In our frozen three-item illustration it is negative with probability .1031; adaptive versions of this particular artificial bank have still more negative values. This is a reason to retain both diagnostics when porting the published code, and to prefer the nonnegative increment variance in a small-bank engineering prototype. It is not a refutation of asymptotic consistency.

### 3. Very accurate predictions can make normal intervals fragile

FAQ Theorem 3.1 proves unbiasedness at a fixed budget and asymptotic coverage under a triangular-array regime, with the draw budget increasing, a positive stabilized variance, and regularity conditions. It does not promise 95% coverage at 20 observations on an 89-task bank. Increasing prediction quality can concentrate the remaining error on a handful of tasks, making a Gaussian approximation worse even while reducing mean-squared error.

An exact stress bank has 89 tasks, 45 positive labels, and a predictor correct on 88 tasks: it misses one positive. Uniform with-replacement sampling produces a nonzero residual only when that one task is drawn. The chance of missing it in 20 draws is \((88/89)^{20}=.797725\). On that event the increment sample variance is zero and its normal interval excludes the truth. The published Eq. 9 can be negative on the same event and is clamped to zero by the source implementation.

| Draw budget | Probability of no residual error observed | Actual coverage, nominal 95% increment-Wald | Actual coverage, clamped Eq. 9 Wald |
|---:|---:|---:|---:|
| 10 | 89.32% | 10.68% | 9.55% |
| 20 | 79.77% | 20.22% | 18.42% |
| 40 | 63.64% | 36.35% | 34.29% |
| 89 | 36.58% | 63.37% | 63.08% |

These are exact binomial/multinomial sums, not Monte Carlo estimates. This stress case is **not** an empirical finding about fitted FAQ on Terminal-Bench. The rare-error sequence also lacks the positive limiting variance assumed by the displayed CLT; it illustrates why that assumption matters. A Bessel correction or replacing 1.96 by a t quantile cannot repair the zero-variance event. A small nonzero logistic smoothing of the binary predictor leaves the no-discovery problem; it does not supply a general coverage guarantee.

For an initial Harbor feature, retain a conservative bounded-outcome interval and label the normal interval exploratory. With fixed precomputed \(m,q\), the residual is in
\([a,b]=[\min_j -m_j/(Nq_j),\max_j(1-m_j)/(Nq_j)]\).
Hoeffding gives radius \((b-a)\sqrt{\log(2/\alpha)/(2B)}\). This can be too wide to be useful on small banks; that is an honest limitation. A sharper finite-bank method from the user's existing without-replacement work should be investigated with its actual theorem, rather than assumed available.

**Finite-sample alternative checked later on 11 October:** [joint hypergeometric inversion](../../experiments/historical-replay/joint_exact_replay.py) avoids a normal approximation for binary labels and a frozen two-stratum design. For each null pair of stratum success counts, it rejects low likelihood-ratio outcomes with null probability at most .05, accepting the boundary tie; inversion gives a joint confidence region. Projecting that region onto the total count and taking its interval hull preserves coverage. Independent review verified this construction, the factorized unconstrained likelihood maximum, support handling, and numerical guards; its [full-grid audit](../../experiments/historical-replay/results/2026-10-11-joint-exact/validation.json) covers all 63,001 null pairs. This is a fixed-bank, fixed-budget guarantee conditional on the frozen partition. Selecting the narrowest interval after seeing outcomes, stopping when it becomes narrow, or claiming simultaneous coverage across models would require additional justification. Width comparisons and the implemented design limits belong in the [statistical-design note](statistical-design.md).

### 4. PPI++ suggests power tuning, with a different finite-bank formula

[PPI++ v2](https://arxiv.org/abs/2311.01453v2), Section 6, introduces a weight on prediction assistance. Its optimality and plug-in interval guarantees are asymptotic in its labeled/unlabeled sampling model. For its mean problem with an independent unlabeled sample of size \(M\), the variance is \(\operatorname{Var}(Y-\lambda f(X))/n+\lambda^2\operatorname{Var}(f(X))/M\); the optimal coefficient includes the factor \(1+n/M\).

Our finite-bank adaptation has a known, exact prediction mean and a uniform sample \(S\) of \(n\) distinct tasks:

\[
\widehat\theta_\lambda=\bar y_S+\lambda(\bar f_N-\bar f_S),\qquad
\operatorname{Var}(\widehat\theta_\lambda)
=\frac{1-n/N}{n}S^2_{y-\lambda f}.
\]

Here \(S^2\) uses denominator \(N-1\). For frozen \(f,\lambda\), the formula and unbiasedness are exact over the sampling design. The unconstrained optimal coefficient is
\(\lambda_*=S_{y,f}/S_f^2\); clipping to \([0,1]\) retains the best population variance in that interval, whose endpoints include classical sampling and full prediction correction. This is established control-variate/model-assisted estimation, not a proposed novel method. The unavailable target-bank coefficient is a diagnostic oracle, not an implementable baseline.

Two operational qualifications matter:

- Tune the deployed coefficient from historical models, or an honest pilot with the remaining-bank correction below. Estimating it on the same tiny sample introduces dependence; exact unbiasedness no longer follows. In our eight-item, three-sample weak-predictor example, same-sample clipping produces bias .03276 and MSE .06004, slightly exceeding classical MSE .05952. The frozen oracle coefficient gives MSE .04712. This does not contradict PPI++'s asymptotic result.
- For a frozen nonuniform proposal, use \(A=y_I/(Nq_I)\) and \(C=f_I/(Nq_I)-\bar f\). Then \(\phi_\lambda=A-\lambda C\), and the optimal coefficient is \(\operatorname{Cov}_q(A,C)/\operatorname{Var}_q(C)\), not the unweighted task covariance formula. Also, setting \(\lambda=0\) does not recover uniform sampling unless the proposal becomes uniform too.

In the exact inverted-predictor example, full prediction correction has variance .14937 versus .05952 for classical sampling; a frozen clipped weight of zero recovers the latter. Historical assistance is valuable when it predicts *within-bank residual structure*. An additive prediction offset cancels out of the uniform difference estimator, so raw prediction bias and classification accuracy are not sufficient efficiency metrics.

### 5. Cross-PPI handles training reuse, but its original sample geometry matters

[Cross-PPI v3](https://arxiv.org/abs/2309.16598v3) trains a predictor leaving out each labeled fold, uses those predictors on an independent unlabeled sample, and rectifies on the held-out labels. Its mean estimator is unbiased under that sampling setup. Its normal inference additionally needs a stability condition on fitted predictions; cross-fitting alone is not a finite-sample confidence guarantee.

For a curated finite bank, naively replacing the independent unlabeled mean by a mean over *all bank coordinates, including the training points*, can introduce bias. Our exact counterexample has \(N=4\), labels \((1,0,0,0)\), two distinct sampled tasks, and two folds. A model memorizes its single training label and predicts zero elsewhere. Every held-out correction excludes its own training label, yet the naive full-bank cross-PPI construction averages .3125 rather than .25, because its imputation mean still contains the memorized training point. This critiques that naive transplantation, **not the paper's estimator under its stated setup**.

The distinct-task restriction matters. Two **independent with-replacement draw folds** each sample the entire fixed bank, including coordinates appearing in the other fold. Conditional on one training fold, the other fold can then correct the fitted predictor over the entire bank without the exclusion above. Section 10 gives this valid alternative and explains why its pooled variance diagnostic still needs care.

An exact alternative is available. Given training set \(A\), let \(U\) be the \(R=N-|A|\) remaining tasks. Fit \(f\) using only \(A\) and external history. Draw a uniform residual sample \(S\subset U\), \(|S|=m\), independently of the remaining labels conditional on the pilot. Then

\[
\widehat\theta_A=\frac1N\left\{
\sum_{j\in A}y_j+\sum_{j\in U}f_j+
\frac Rm\sum_{j\in S}(y_j-f_j)\right\},
\]

\[
E[\widehat\theta_A\mid A,y_A]=\theta,\qquad
\operatorname{Var}(\widehat\theta_A\mid A,y_A)
=\left(\frac RN\right)^2\frac{1-m/R}{m}S^2_{U,y-f}.
\]

This accepts an adaptively chosen pilot so long as the residual sampling rule is genuinely uniform on its remainder. The pilot's observed labels are useful exact contributions, not discarded training cost. A random split of an SRS sample into training and held-out folds has the required conditional geometry: conditional on a training fold, its held-out fold is uniform in the remainder. Averaging the resulting \(\widehat\theta_A\)'s is unbiased; its variance must account for dependence between fitted folds, so one must not simply add fold variances as if independent. The corrected construction returns .25 in the exact example.

This provides a candidate practical baseline: an initial representative batch estimates the new model's factors or calibration; a larger parallel residual batch corrects the remaining bank. A slope-only instance is evaluated below. A target-adaptive batch planner and an inference method should be evaluated separately. Full sequential factor updates are not mandatory to obtain useful historical assistance.

### 6. Agent stochasticity changes the available gain

For fresh independent rewards \(Y\mid I=j\sim\operatorname{Bernoulli}(p_j)\), a frozen correction with predictor \(m_j\) has per-draw variance

\[
\operatorname{Var}(\phi)=\frac1{N^2}\sum_j
\frac{p_j(1-p_j)+(p_j-m_j)^2}{q_j}
-(\bar p-\bar m)^2.
\]

For a fixed realized label bank, replace the numerator by \((y_j-m_j)^2\). These expressions describe different experiments. Correct predictions of *success probabilities* remove between-task uncertainty but leave fresh-run randomness in a prediction-corrected estimate. Under one independent run per task, the simple full-bank average has variance \(N^{-2}\sum_jp_j(1-p_j)\), whereas the realized-bank design variance is zero after every bank label is known. Neither quantity is uncertainty about a new task population.

For fixed query count, the proposal minimizing the displayed variance is proportional to the square root of the expected squared residual. The familiar \(\sqrt{p_j(1-p_j)}\) rule is its correctly calibrated special case. Historical uncertainty estimates can miss systematic errors on shifted models; a nonzero uniform mixture protects support, while historical held-out residual calibration addresses efficiency.

Costs need their own objective. With frozen proposals and cached deterministic task-attempt labels, the expected number of paid distinct executions is \(\sum_j[1-(1-q_j)^B]\); with known unit costs it is \(\sum_jc_j[1-(1-q_j)^B]\). Fresh stochastic repeats generally cost \(B\) executions. The rule \(q_j\propto\sqrt{v_j/c_j}\) follows for a centered oracle residual and an expected-cost approximation; it is not automatically optimal for cached duplicates, hard deadlines, or nonzero residual mean. The prototype should call such cost weighting a heuristic until its actual objective is evaluated.

**Repeated-outcome follow-up, 11 October:** the [Marin repeated-outcome analysis](../../experiments/repeated-outcome-replay/report.md) separates task sampling and recorded-attempt sampling exactly. Independent review confirmed its formulas, target exclusion, and saved-table claims; all three enumeration tests pass. Its approximately 5% median variance reduction with one sampled attempt, versus 68% with a full recorded task average, concerns **uniform task selection with a frozen historical correction**. It does not bound every possible allocation method. The 128 recorded attempts are a finite population, not 128 known true success probabilities.

In particular, define the conditional squared-residual risk for a genuinely fresh binary outcome by

\[
a_j=E[(Y_j-m_j)^2]=p_j(1-p_j)+(p_j-m_j)^2.
\]

Holding predictions fixed and drawing \(B\) independent fresh attempts with replacement, Cauchy–Schwarz gives the exact allocation optimum within the correction-estimator family (for positive \(a_j\)):

\[
q_j^*=\frac{\sqrt{a_j}}{\sum_k\sqrt{a_k}},\qquad
\min_q\operatorname{Var}(\widehat\theta_B)
=\frac1B\left[\left(\frac1N\sum_j\sqrt{a_j}\right)^2
-(\bar p-\bar m)^2\right].
\]

This is an oracle comparison, since the true \(p_j\)'s are unknown. A deployed proposal needs historical or previously observed residual-risk estimates, frozen before its own draws, plus positive-support protection. Even if prediction is calibrated, redistributing attempts according to \(\sqrt{p_j(1-p_j)}\) can improve on uniform allocation's within-attempt component. When prediction is misspecified, \((p_j-m_j)^2\) also matters: uncertainty \(m_j(1-m_j)\) alone can neglect confident errors. For binary labels, \(a_j=p_j(1-2m_j)+m_j^2\); historical held-out squared errors directly target this risk, without needing to identify its noise and calibration components separately. This suggests a concrete future comparator, not an efficacy result established by the recorded-count analysis.

Three execution contracts must remain distinct:

| Contract | What a task census establishes |
|---|---|
| One fixed saved label per task | All labels are known; design uncertainty about their mean is zero. Reusing a label is not another independent attempt. |
| Fixed bank of \(M\) saved attempts per task, with \(r\) sampled without replacement | Task-selection uncertainty is zero; attempt-selection variance is \((1-r/M)W/(Nr)\), which vanishes only at \(r=M\). |
| Fresh independent attempts with fixed task probabilities | With \(r\) fresh attempts on each task, variance remains \(\overline{p(1-p)}/(Nr)\); there is no finite-\(M\) correction. |

Under an additional independent-generating-attempt model, uncertainty about fresh performance satisfies
\(\operatorname{Var}(\widehat\theta-\bar p)=E[\operatorname{Var}(\widehat\theta\mid\text{saved bank})]+\operatorname{Var}(\theta_{\rm saved})\)
for a conditionally unbiased saved-bank estimator. For \(M\) independent recorded attempts per task, the final term is \(\overline{p(1-p)}/(NM)\). More replay draws cannot remove it. After a genuine task census, fresh repeats can instead be allocated as \(r_j\propto\sqrt{p_j(1-p_j)}\) at fixed total count (with a lower bound of one and integer rounding); this minimizes \(N^{-2}\sum_jp_j(1-p_j)/r_j\) in its continuous relaxation. Correlated attempts, model drift, startup costs, and shared infrastructure failures require a different calculation.

### 7. Real public-bank test: a small pilot did not pay for slope learning

**Completed 11 October:** [two-stage replay](../../experiments/faq-math-audit/results/two-stage-2026-10-11-v2/manifest.json), [154 metric rows](../../experiments/faq-math-audit/results/two-stage-2026-10-11-v2/metrics.csv), and [exact tiny-bank verification](../../experiments/faq-math-audit/results/two-stage-2026-10-11-v2/exact-tiny-bank.json). This uses the independently audited 11-model × 500-task SWE-bench public bank and recorded costs from [the public replay](../../experiments/historical-replay/README.md). Each held-out model uses the other ten model rows as history. All methods buy the same 100 distinct task labels, with 2,000 separately seeded uniform permutations, shared across methods. No new agent was run.

The predictor is the historical task mean. A historical slope is tuned with nested leave-one-historical-model-out covariance; target pilot slopes use only 10, 25, or 50 observed pilot outcomes, clipped to [0,1]. The remaining labels are one parallel uniform sample of the remaining bank. Only a slope can change this estimator: adding an intercept \(a\) to the predictor contributes \(Ra\) in its prediction sum and \(-Ra\) in its residual correction, so it cancels exactly.

| Pilot labels (out of 100 total) | Frozen historical slope, RMSE | Pilot-fitted slope, RMSE | Pilot-fitted slope with pilot information reused, RMSE |
|---:|---:|---:|---:|
| 0 | 2.439 pp | — | — |
| 10 | 2.550 pp | 2.725 pp | 2.595 pp |
| 25 | 2.745 pp | 2.779 pp | 2.464 pp |
| 50 | 3.291 pp | 3.304 pp | 2.446 pp |

Values are the arithmetic mean of the 11 held-out-model RMSEs. Ordinary uniform sampling of 100 labels has 4.023 pp mean RMSE. The normal-interval coverage for the no-pilot historical method is 94.45% over these repetitions; those intervals remain approximations. All methods have exactly 100 unique labels and identical paired historical costs, with expected cost fraction .20 under this uniform task design. This is retrospective performance on a selected public model bank, not measured live savings or chronological checkpoint validation.

The unchanged-slope columns expose an exact sample-splitting penalty. For a uniform pilot of size \(a\), total labels \(B\), and a fixed residual function, the remainder-only estimator's variance relative to the all-\(B\) SRS correction is

\[
\frac{B(N-a)}{N(B-a)}.
\]

For \(N=500,B=100\), this is 1.0889, 1.2667, and 1.8 at pilot sizes 10, 25, and 50. The pilot must improve residual variance enough to pay that penalty; merely correcting a mean offset cannot do it.

An additional safe ablation reuses the pilot's inferential information. Let \(T_P\) be the ordinary prediction-corrected pilot estimate using the **frozen historical** predictor, and \(T_R\) the honest remainder estimate using the pilot-fitted predictor. Both are unbiased; \(E[T_R\mid\text{pilot}]=\theta\) implies \(\operatorname{Cov}(T_P,T_R)=0\). For a deterministic weight \(w\),

\[
T=wT_P+(1-w)T_R,\qquad
\operatorname{Var}(T)=w^2\operatorname{Var}(T_P)+(1-w)^2\operatorname{Var}(T_R).
\]

Choosing \(w=a(N-B)/(B(N-a))\) makes this combination **exactly equal**, for every sample, to the ordinary all-\(B\) correction when the slope does not change. The script checks that pointwise identity. Applying this weight to the pilot-fitted slope largely removes the splitting penalty, but does not improve average variance over the frozen baseline: ratios are 1.1305, 1.0193, and 1.0044 for pilots of 10, 25, and 50. An exact six-item enumeration with 90 pilot/remainder designs confirms unbiasedness and unbiased variance estimation for both the plain and combined estimators.

The shifted GPT-5-mini target also sees no material improvement: frozen RMSE is 3.420 pp; the combined pilot variants are 3.500, 3.429, and 3.428 pp. The conclusion is narrow and useful: **in this bank, learning one clipped calibration slope from a small target pilot adds little to historical prediction correction**. Factor adaptation, nonlinear recalibration, different task-selection policies, and true chronological drift remain separate questions. A simple all-before-dispatch predictor is a strong baseline to beat before introducing extra adaptive infrastructure.

### 8. Isolating task-bank size from predictor history

**Design clarification, 11 October (12 October UTC):** the [full SWE-bench replay](../../experiments/swe-full-replay/run_replay.py) compares a full agentic submission bank with predetermined random 500-task subbanks of that *same* bank. Historical columns and fitted predictions are held fixed, and each estimator targets its declared bank's own mean. This avoids attributing a difference between old heterogeneous full-benchmark submissions and newer Verified model runs to task count alone. The full bank's canonical 2,294 task IDs were independently extracted from the [official dataset at revision `e48e2bd`](https://huggingface.co/datasets/princeton-nlp/SWE-bench/tree/e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6); source-audit provenance accompanies the experiment. Public submission score and success among explicitly graded executions remain distinct endpoints.

There is a useful exact null expectation before running FAQ. Fix the full-bank residual vector \(r=y-f\), full size \(N\), and a uniformly chosen subbank \(A\) of size \(M\). The ordinary finite-population sample variance satisfies \(E_A[S^2_{r,A}]=S^2_{r,N}\). At the same distinct-label budget \(B\),

\[
\frac{E_A[\operatorname{Var}(\widehat\theta_A\mid A)]}
{\operatorname{Var}(\widehat\theta_N)}
=\frac{1-B/M}{1-B/N}.
\]

Thus a smaller bank does not by itself worsen exact fixed-budget SRS precision about its own mean: at \(B=100,M=500,N=2294\), the expected variance ratio is approximately .8365. At a fixed sampling *fraction*, the larger bank instead permits more labels, which explains its lower variance. These are different budget comparisons. The runner's exact tiny-bank enumeration checks this identity. If the scientific target remains the *full-bank* mean, uncertainty from selecting the 500-task subbank must also be included; uniform sampling of \(B\) tasks within a uniform subbank is marginally an ordinary full-bank SRS of size \(B\).

For uniform with-replacement FAQ draws and a frozen predictor, variance is \(\operatorname{Var}_{I\sim\mathrm{Unif}}(r_I)/B\), without the SRS finite-population correction. Increasing bank size mainly changes duplicate incidence and the available residual distribution at a fixed draw budget. Normal-approximation quality still depends on rare residual events and importance weights: the expected number of observed rare residuals is \(B\) times their proposal mass, not the raw number of benchmark tasks. The mathematical identity alone does not predict the effect of nonlinear online factor adaptation. That requires the matched-history, fixed-factor, fixed-budget replay, with uniform with-replacement and uniform SRS retained as separate baselines.

### 9. Ten concurrent tasks: estimator, honest bounds, and delayed feedback

**Design review, 11 October 2026 (12 October UTC):** this section derives the statistical contract for the requested ten-task implementation. It does not assert that a rolling asynchronous executor has been implemented or validated. The pinned [FAQ estimator and update order](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/faq_final.py) computes the correction before each posterior update; batching must preserve that timing distinction.

#### Fixed batches of ten

For batch \(k\), freeze a predictor \(m_{k,j}\) and positive proposal \(q_{k,j}\) before drawing its \(b_k\leq10\) indices independently with replacement. Let \(r_{k,j}=y_j-m_{k,j}\). Each draw contributes

\[
\phi_{k,i}=\bar m_k+\frac{r_{k,I_{k,i}}}{Nq_{k,I_{k,i}}},\qquad
\widehat\theta_B=\frac1B\sum_k\sum_{i=1}^{b_k}\phi_{k,i},
\quad B=\sum_k b_k.
\]

Given information available before the batch, its increment mean is \(\theta\), and its per-draw variance is

\[
v_k=\frac1{N^2}\sum_j\frac{r_{k,j}^2}{q_{k,j}}
-(\theta-\bar m_k)^2.
\]

Consequently \(\operatorname{Var}(\widehat\theta_B)=B^{-2}\sum_k b_k E[v_k]\). The expectation accounts for prior-batch learning; conditioning retrospectively on the entire realized policy sequence is not the same calculation. Deterministic proposal governors may also advance within the batch while the predictor stays frozen: replace \(v_k\) by its draw-specific version and retain each actual probability. Averaging batch means equally would mishandle a shorter final batch. The increment variance estimator in Section 2 remains exactly unbiased in expectation, and its normal interval remains approximate.

#### A finite-budget confidence demonstrator

At each dispatch, retain the predictable support endpoints

\[
a_t=\min_j\frac{-m_{t,j}}{Nq_{t,j}},\qquad
b_t=\max_j\frac{1-m_{t,j}}{Nq_{t,j}},\qquad L_t=b_t-a_t.
\]

The increment lies in \([\bar m_t+a_t,\bar m_t+b_t]\). Its conditional support **width** is \(L_t\); adding \(\bar m_t\) does not increase that width. If predictions lie in [0,1] and \(q_{t,j}\geq\tau/N\), then \(L_t\leq2/\tau\). Conditional Hoeffding's lemma, followed by iterated expectation, yields for every positive \(\lambda\) fixed before observing target outcomes:

\[
E\exp\left\{\pm\lambda\sum_{t=1}^B(\phi_t-\theta)
-\frac{\lambda^2}{8}\sum_{t=1}^B L_t^2\right\}\leq1.
\]

Markov's inequality for each sign and a two-tail union bound therefore give the finite-sample interval

\[
\left[\widehat\theta_B-r_B,\widehat\theta_B+r_B\right]\cap[0,1],
\qquad
r_B=\frac{\log(2/\alpha)}{\lambda B}
+\frac{\lambda}{8B}\sum_{t=1}^B L_t^2.
\]

The ranges can be random because they were determined before their own draws. A simple declared choice is \(\lambda=\sqrt{8\log(2/\alpha)/(B L_{\rm ref}^2)}\) with \(L_{\rm ref}=2\). The reference is a tuning scale, **not an assumption that every actual range is at most two**. The formula remains valid when actual ranges are larger, though it may be very wide. This is a direct specialization of the standard exponential-supermartingale construction; see [Howard et al., Section 2](https://arxiv.org/html/1808.03204v5#S2) for the general framework. The proof above is sufficient for the fixed-budget use here.

One must not minimize this expression over an outcome-dependent \(\lambda\) without a penalty. In particular, inserting the realized \(\sum L_t^2\) into a square-root Hoeffding formula is not justified by the fixed-\(\lambda\) argument. An optional extension predeclares \(J\) positive values \(\lambda_1,\ldots,\lambda_J\), replaces \(\log(2/\alpha)\) by \(\log(2J/\alpha)\), and takes the smallest resulting radius. The union bound then permits that selection. Taking the narrowest of several separately 95% intervals without such accounting is not generally a 95% procedure.

For a wholly precomputed policy, deterministic \(W=\sum L_t^2\) permits the familiar optimized radius \(\sqrt{W\log(2/\alpha)/(2B^2)}\). For adaptive proposals, the conservative deterministic bound \(W\leq4B/\tau^2\) also works, but can be vacuous. These bounds are honest reference intervals, not a promise of useful width. The exact uniform/stratified finite-bank methods from Section 3 remain useful comparators under their own sampling designs. Neither an exact unbiased variance estimate nor a favorable coverage replay turns a Wald interval into a finite-sample guarantee.

Intersecting a valid interval with deterministic observed-bank identification bounds preserves coverage. A genuine fixed-label census establishes the exact bank mean, even if a probabilistic interval happens to exclude it on its failure event. Report the singleton in that case. Any missing selected reward prevents the original completed-draw calculation unless the evaluation protocol already defines that terminal status as a reward; otherwise retain missingness and the associated identification bounds.

#### Ten workers need not imply ten-task barriers

A barrier design waits for all ten assigned outcomes and then updates. A rolling design fills each free worker slot using outcomes available at that instant. Both can use the same correction if the assignment randomization is independent, its recorded \(q_t\) is the actual conditional draw law, and each dispatch freezes its predictor, mean, probability, and support range. Index inference by **assignment order**, and include all \(B\) assignments after they are terminal. For fixed bank labels, a mathematical filtration can include all earlier assigned indices and scheduler history; their labels are fixed constants even when the executor has not returned them. The dispatch-time conditional-mean argument therefore survives delayed feedback.

Do not apply that argument to the first \(B\) *completed* jobs after launching more, or to whatever finishes by a deadline. Completion is potentially outcome-dependent selection. A pending job must not be treated as a failure unless that is the prespecified timeout/scoring rule. Adaptive rolling schedules may produce different future assignments under different completion orders; this is allowed by the argument. In contrast, a completely preplanned design must produce identical estimates when only completion order changes.

For cached fixed labels, keep duplicate draw identities and their separate corrections even when one execution supplies their shared reward; posterior updates on a repeated cached label are a learning heuristic, not independent evidence. Suppressing duplicates by resampling changes the proposal law and is a different statistical design. For fresh stochastic attempts, duplicate task IDs mean additional executions and fresh rewards; the analogous target is \(\bar p\), and the variance adds \(p_j(1-p_j)\) as in Section 6. Extending the delayed-feedback proof then requires fresh rewards to have the declared conditional mean despite scheduler history. Shared failures, drift, or correlated attempts may violate that assumption.

#### Cold start and validation priorities

- A ten-draw uniform warmup is part of the same total budget. Retain its original corrected increments and use its labels only for later predictions. FAQ's initial tempering already tends toward uniform sampling, so improvement is an empirical question. This differs from discarding an initial pilot from inference, whose penalty is quantified in Section 7.
- A historical factor-coordinate median is a permissible predeclared initialization, but it depends on the chosen factor basis. It is not automatically a coordinate-invariant robust center. Covariance regularization/inflation and historical held-out residual-risk calibration are additional hypotheses; they require historical validation before being promoted to target-tested improvements.
- Tests should cover a shorter final batch, immutable dispatch records, exact tiny-bank unbiasedness and increment-variance identities, fixed-\(\lambda\) coverage by enumeration, and retention of every duplicate draw. A rolling executor additionally needs label-dependent duration tests with exactly \(B\) assignments, plus a negative control that intentionally selects fast completions. Barrier replay alone cannot validate it.
- Keep evaluation protocol, attempt semantics, task bank, history split, budget, factor rank, and tuning rules fixed across methods. Distinguish closer scaffold-controlled model banks from heterogeneous public submission replications. Report Monte Carlo uncertainty for paired method differences and coverage, alongside interval width and unique executions. A curve at several fixed budgets is not a validated stopping rule or simultaneous confidence band.

**Implementation check before the batch-ten replay launch:** independent enumeration of [the actual runner](../../experiments/swe-full-replay/batch10_study.py) used \(N=2,B=11\), all four binary banks, and all \(2^{11}=2048\) index paths for each of the scheduled, ten-uniform-warmup, and fourfold-prior-covariance variants. The fixture uses \(U=(-1,1)^T\), \(V=(.8,-.6)^T\), and prior covariance 1. Uniform variates 0 and the largest floating-point value below 1 force each two-index path; multiplying its recorded selected probabilities gives its exact design mass. Total masses equal one, estimator bias is below \(4.5\times10^{-16}\), and the expected increment-variance estimate differs from actual variance by less than \(3.5\times10^{-18}\). The fixed-\(\lambda\) bound covers all paths in this conservative tiny fixture. The separated state/proposal calculation also agrees numerically with the existing FAQ adaptation at varied steps and budgets. These checks validate the short final batch and the two initialization changes; they do not validate a rolling executor or establish useful interval width.

### 10. What the implementation retains from FAQ, and how PPI fits

**Fidelity review, 12 October 2026:** the report's phrase "adaptation, not reproduction" means that the implementation retains FAQ's core algorithm while changing its experiment, settings, execution schedule, and some numerical conventions. It does not mean that an unrelated unnamed estimator replaced FAQ. The code comparison is between pinned [upstream FAQ](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/faq_final.py), its [factor fitting](https://github.com/skbwu/efficiently-evaluating-llms/blob/10f05caa56ee553f2a3e31195a7313e13922a71b/factor_models_final.py), our [NumPy port](../../experiments/batched-faq-replay/batched_faq.py), and the [batch-ten runner](../../experiments/swe-full-replay/batch10_study.py).

| Component | What the current study does | Relationship to released FAQ |
|---|---|---|
| Historical predictor | Logistic low-rank model \(m_j=\operatorname{sigmoid}(u^T v_j)\); fit historical model/task factors with BCE and AdamW | Same model and optimization form; NumPy float64 and a different random-number implementation, so no identical fitted-weight claim |
| Initial target factor | Historical factor mean and covariance | Same default; uniform warmup and fourfold covariance are explicitly separate ablations |
| Online learning | Rank-one Laplace covariance update, followed by a mean update using the new covariance | Same equations; after a batch, apply updates in assignment order using the progressively updated learning state |
| Task selection | Mixture of \(\sqrt{m(1-m)}\) uncertainty and posterior-information scores; tempering and uniform exploration | Same nondegenerate score equations and governor form; settings are prescribed, not selected by the paper's validation procedure |
| Score estimate | Each draw uses its original prediction mean, predicted selected label, and actual propensity in the FAQ correction | Same importance-corrected estimator; batching preserves its fixed-budget unbiasedness |
| Statistical batching | Freeze factor state for ten assignments; advance deterministic governors per draw; update after all ten | An extension of the paper's one-label-at-a-time feedback; a shorter last batch retains its correct draw weight |
| Uncertainty report | Original Eq. 9 diagnostic, plus increment variance and a separate proved fixed-\(\lambda\) bound | Eq. 9 is retained; the added diagnostics/bound are not claimed as the paper's interval implementation |
| Experimental setting | Five inspected SWE targets, fourteen other historical conditions, rank two, fixed absolute budgets, paired randomization | New exploratory benchmark adaptation; neither the paper's large QA matrices, chronological split, tuned rank/policy, nor its complete experiment reproduction |

There is a small, real numerical divergence in the active score. Upstream evaluates it with log-softmax and floors on the uncertainty and projected-gradient terms. The port evaluates the algebraic score directly and uses a uniform fallback when its sum is at most \(10^{-30}\). In an ordinary nondegenerate fixture the scores agree within \(2.3\times10^{-16}\), and the posterior update agrees within \(1.2\times10^{-16}\). At zero covariance, however, the upstream gradient floor gives active weights proportional to \(m_j(1-m_j)\), while our fallback is uniform. This is a difference in a degenerate numerical branch, not a demonstrated source of the measured gains or an unbiasedness failure: the correction remains valid with either positive proposal when its actual probabilities are retained. The sigmoid guard, floating-point precision, and random-number generators also preclude bit-for-bit equivalence. No new estimator bug was found in this audit.

The released factor/policy workflow validates its settings before the final test; our rank two and \((\beta_0,\rho,\gamma,\tau)=(1,.5,.5,.1)\) are fixed exploratory settings. A favorable or unfavorable replay therefore measures this specified adaptation, not the best achievable FAQ configuration on SWE. Our uniform comparator also uses exactly \(B\) with-replacement draws, whereas the paper's released baseline uses Bernoulli inclusion with expected budget \(B\). The normal endpoint conventions differ. The [plotting audit](../../experiments/swe-full-replay/PAPER_PLOT_PROTOCOL.md) records those distinctions.

#### PPI is the correction principle, not a competing task scheduler

For frozen predictions \(f_j\) and uniform with-replacement draws, FAQ's correction simplifies exactly to

\[
\widehat\theta_{\rm PPI}=\bar f_N+
\frac1B\sum_{t=1}^B(y_{I_t}-f_{I_t}).
\]

Thus the existing `frozen_prediction_uniform` baseline is already the **fixed-bank mean version of prediction-powered inference**, using FAQ's frozen factor predictor. It is not an uncorrected prediction average. FAQ adds a particular historical factor model, online learning, and active nonuniform selection around this correction principle. The original PPI paper handles many other estimands and a labeled/unlabeled sampling setup; this mean identity does not reproduce all of that framework. Here every task's prediction is available, so its finite-bank mean is exact and has no independent-unlabeled-sample estimation variance.

A matched comparison can vary one ingredient at a time: keep the same task bank and uniform draws, compare factor predictions with historical task means, then compare full assistance \(\lambda=1\) with a historically frozen power weight, same-sample fitted weight, or honestly cross-fitted weight. PPI++ motivates efficient power tuning; it does not promise exact unbiasedness or finite-sample Wald coverage for every same-sample plug-in weight. Active FAQ can still be evaluated on the same budget, but changing both predictor and sampling policy should not be attributed to PPI's correction alone.

#### Independent draw-fold cross-fitting is valid, but fold errors interact

Let \(S_1,S_2\) be two independent uniform with-replacement draw folds. Freeze a historical predictor \(f\); learn a clipped slope \(\lambda_k\) using fold \(S_k\). With \(A_k=\bar y_{S_k}\) and \(C_k=\bar f_N-\bar f_{S_k}\), form

\[
T_1=A_1+\lambda_2 C_1,\qquad
T_2=A_2+\lambda_1 C_2,\qquad
T=\frac{n_1T_1+n_2T_2}{n_1+n_2}.
\]

Conditional on the opposite fold, \(E[T_k\mid S_{3-k}]=\theta\), hence \(T\) is exactly unbiased under this sampling design. Repeated task IDs across folds do not break independence of their randomized indices conditional on the fixed label bank. This is a scalar-calibration adaptation of cross-fitting, not a reproduction of cross-PPI's trained-predictor experiments. The same conditional-mean argument allows a more general predictor trained on the opposite fold if its mean over the full bank is computed and its correction fold remains independent uniform sampling over that full bank.

The fold estimates are not generally independent. For the fixed-\(f\), scalar-slope construction above, expansion gives

\[
\operatorname{Cov}(T_1,T_2)
=E[\lambda_1 C_1]\,E[\lambda_2 C_2].
\]

For equally sized folds and the same learning rule, this is a nonnegative square. Consequently pooling the two folds' fitted residuals into ordinary sample variance divided by \(B\) is not an exactly unbiased finite-sample variance estimator. That normal interval can be retained as a clearly labeled diagnostic, alongside realized replay variance and coverage; the Section 2 martingale argument does not apply to these mutually trained folds.

Two elementary honest interval constructions are available for this comparison. For a same-sample clipped \(\lambda\), simultaneously bound the frozen \(\lambda=0\) and \(\lambda=1\) estimators using Hoeffding and error probability \(\alpha/2\) for each. Their radii are
\(r_0=\sqrt{\log(4/\alpha)/(2B)}\) and
\(r_1=(1+\max f-\min f)r_0\).
Because \(T_\lambda=(1-\lambda)T_0+\lambda T_1\), the radius \((1-\lambda)r_0+\lambda r_1\) is valid for **any data-chosen** \(\lambda\in[0,1]\), despite possible point-estimator bias. For the two-fold estimator, bound each \(T_k\) conditionally on its opposite fold using support width \(1+\lambda_{3-k}(\max f-\min f)\), \(n_k\) draws, and error probability \(\alpha/2\). Unconditioning, taking the union bound, and combining the two radii with weights \(n_k/B\) gives coverage at least \(1-\alpha\). These are conservative finite-bank bounds developed for the replay contract, not the original PPI++ or cross-PPI normal intervals.

### Implications for the next Harbor comparison

1. Compare uniform, historical strata, frozen power-tuned prediction correction, and the actual FAQ factor policy on held-out historical model rows. Keep model-family exclusions and protocol identity checks; report residual variance, bias, coverage, distinct tasks, executions, and costs separately.
2. Compare batch sizes with the same model history and query budget before attributing wall-clock gains to statistics. Include an all-before-dispatch plan as a useful low-maintenance baseline.
3. Keep assignment-time predictions and propensities immutable. Compute inference over the fixed planned draws, and preserve failed/incomplete execution status separately from graded reward.
4. Validate finite-bank and stochastic-repeat modes separately. Use the exact small-bank stress cases as statistical regression checks, and report approximate intervals as approximate.
5. Discuss the existing oracle-semantic question and the user's without-replacement result with Skyler before proposing any theorem-level contribution or public criticism.
