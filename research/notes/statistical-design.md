# Statistical design: estimands before algorithms

These are working derivations and proposed designs. The one-checkpoint estimator, square-root allocation, exact stratified interval, and randomized telescoping principle are established statistical ideas. Their appearance here is not a novelty claim. See [Active Statistical Inference](https://proceedings.mlr.press/v235/zrnic24a.html), [confidence sequences](https://arxiv.org/abs/1810.08240), and [Rhee–Glynn](https://web.stanford.edu/~glynn/papers/2015/RheeG15.pdf).

## 1. Three different targets

Fix the agent, including model, prompt/scaffold, tools, environment, sampling settings, task budget, and verifier version.

1. **Realized finite bank:** \(\theta_{\mathrm{fixed}}=N^{-1}\sum_jY_j\), where one complete outcome for each task/seed has been fixed. Retrospective replay can give exact design-based inference for this bank.
2. **Stochastic performance on a fixed task bank:** \(\mu_{\mathrm{bank}}=N^{-1}\sum_j\mathbb E_s[Y_{j,s}]\). The seed includes model and environment randomness. A single stored trajectory per task does not reveal every task's success probability.
3. **New-task generalization:** \(\mu_{\mathrm{pop}}=\mathbb E_{T,s}[Y_{T,s}]\). This requires a defined task population and assumptions about how benchmark tasks represent it.

Sampling uncertainty, run-to-run variation, and between-task generalization uncertainty are different quantities. An exact finite-bank interval collapses at a census of the stored bank; an interval for stochastic success or a task population need not.

### Small-bank planning: exact calculations, 11 October 2026

The [small-bank planning experiment](../../experiments/small-bank-planning/README.md)
inverts the existing equal-tailed hypergeometric interval at every possible
observed count. For **89 fixed binary outcomes**, uniform sampling without
replacement needs **75 tasks** before this particular 95% interval has full
width at most 0.10 for *every* possible observed count. Width at most 0.05 needs
85 tasks. For 100 outcomes the corresponding counts are 79 and 94. These are
fixed-budget properties of a classical baseline, **not lower bounds for all
history-assisted methods**, and not evidence about TB4's task count or labels.
The interval need not be centered on the sample mean; “full width 0.10” is the
precise claim. [Full table](../../experiments/small-bank-planning/results/2026-10-11/precision_thresholds.csv).

For stochastic attempts, suppose task j has success probability p_j, and m_j
is a prediction fixed before observing this target run. Select n distinct
tasks uniformly and run r independent attempts per selected task. For
\(\widehat\mu=\bar m+\overline{(\bar Y-m)}_S\), the exact variance is

\[
\operatorname{Var}(\widehat\mu)
=\frac{1-n/N}{n}S_{p-m}^{2}
+\frac{1}{nrN}\sum_{j=1}^{N}p_j(1-p_j),
\quad
S_{p-m}^{2}=\frac{1}{N-1}\sum_j[(p_j-m_j)-\overline{p-m}]^2.
\]

The law of total variance separates task sampling from attempt noise. An oracle
m=p removes the first term, but the residual-corrected estimator still pays the
second. At a census with N=89 and p_j=0.5, one attempt/task has standard error
0.053; three attempts/task reduce it to 0.031. The associated normal reference
half-widths are about 0.104 and 0.060, respectively; these are scale illustrations,
not promised confidence bounds. Five exact tests, including enumeration of
every sampled subset and Bernoulli outcome on a small bank, verify the formula.
Correlated attempts or shared infrastructure shocks require covariance terms.

Regression monitoring can be a better use case than estimating an absolute
score very precisely, but its decision target matters. If exactly four of 89
fixed tasks changed, observing at least one changed task with probability 95%
requires 47 uniform distinct draws; at 17 draws, the chance of missing all four
is 42.1%. This follows from
\(\Pr(\text{miss all})=\binom{N-k}{n}/\binom{N}{n}\).
It is a detection calculation for a specified changed subset, **not a generic
significance test for a net score regression**: improvements can offset failures,
and fresh attempt noise can mimic changes.
[Change-detection table](../../experiments/small-bank-planning/results/2026-10-11/change_detection.csv).

A score at budget B means the result of the specified policy at B. A verifier failure or timeout at B is not automatically censored: it can be the actual outcome of that bounded-budget policy. Stopping at an earlier audit checkpoint creates an unobserved counterfactual outcome at B. A success-time survival model changes the target and cannot identify behavior beyond all observed budgets without extra assumptions.

## 2. One-checkpoint randomized continuation

Let \(H_i\) contain information actually available at a checkpoint. Set a prediction \(m_i=m(H_i)\in[0,1]\) and a continuation probability \(\pi_i=\pi(H_i)\in(0,1]\). Draw \(R_i\sim\mathrm{Bernoulli}(\pi_i)\), independently of the future trajectory conditional on the available history. Continued runs follow the original agent protocol unchanged. Define

\[
Z_i=m_i+\frac{R_i}{\pi_i}(Y_i-m_i),\qquad
\widehat\theta=\frac1N\sum_iZ_i.
\]

Conditioning on a fixed full trajectory, \(\mathbb E_R Z_i=Y_i\). Conditioning only on its prefix, \(\mathbb E[Z_i\mid H_i]=\mathbb E[Y_i\mid H_i]\). Predictor correctness is not needed for either identity. Known positive audit probabilities are needed. A deterministic rule with \(\pi=0\) in a region cannot recover unobserved outcomes there without modeling assumptions.

For a fixed bank and independent coins,

\[
\operatorname{Var}_R(\widehat\theta)
=\frac1{N^2}\sum_i\left(\frac1{\pi_i}-1\right)(Y_i-m_i)^2,
\]

with unbiased estimator

\[
\widehat V=\frac1{N^2}\sum_i
\frac{R_i(1-\pi_i)}{\pi_i^2}(Y_i-m_i)^2.
\]

Unbiased variance estimation does not make a normal interval reliable when influential residuals are rare. Nor does it imply the estimator remains unbiased when one stops at a data-dependent time. A confidence sequence can provide stopped-time coverage without that latter unbiasedness claim.

For independent stochastic runs, applying total variance gives

\[
\operatorname{Var}(Z)=\operatorname{Var}(Y)
+\mathbb E\!\left[\left(\frac1{\pi(H)}-1\right)(Y-m(H))^2\right].
\]

The extra variance is the price of censoring. This expression includes the original outcome variance, unlike the conditional finite-bank expression. Shared infrastructure shocks, common random seeds, or other cross-run dependence require covariance terms or a suitable design.

## 3. Cost-aware continuation

For a static planning problem, let

\[
v_i=\mathbb E[(Y_i-m_i)^2\mid H_i],\qquad
c_i=\mathbb E[\text{remaining cost}\mid H_i].
\]

Minimizing \(\sum_iv_i/\pi_i\) subject to \(\sum_ic_i\pi_i\le C\) and a probability floor gives

\[
\pi_i=\operatorname{clip}_{[\pi_{\min},1]}
\left(a\sqrt{v_i/c_i}\right).
\]

The multiplier enforces the expected budget. In deployment both moments must be predicted from separate data or past observations. Using the held-out trajectory's realized residual or remaining duration is an oracle diagnostic, not an implementable policy. Predictor confidence \(m(1-m)\) estimates residual variance only under calibration assumptions; overconfidence under shift is particularly dangerous.

This allocation does not enforce a hard realized cost cap. For heterogeneous and heavy-tailed run costs, track expected cost, realized cost distribution, overshoot, and wall-clock separately. Prefix costs are already incurred for all inspected runs. Logging, judge calls, training, container setup, and monitoring delay belong in the end-to-end accounting.

### When can buying a prefix pay off?

An illustrative IID model assumes constant full-run cost 1, prefix fraction r, constant continuation probability p, and a calibrated predictor \(m(H)=\mathbb E[Y\mid H]\). Put

\[
\kappa=\frac{\mathbb E\operatorname{Var}(Y\mid H)}{\operatorname{Var}(Y)}.
\]

Relative cost times variance, compared with fully running an IID sample, is

\[
G(p)=[r+(1-r)p]\,[1+(p^{-1}-1)\kappa].
\]

For \(0<\kappa<1\), the unconstrained optimum is

\[
p^*=\sqrt{\frac{r\kappa}{(1-r)(1-\kappa)}}
\]

clipped to the permitted range. An interior gain requires \(\kappa<1-r\). For r=0.1 and \(\kappa=0.1\), the optimal p is about 0.111 and G is 0.36. This is an analytical idealization, not an agent benchmark result. If \(\kappa=1\), paying for a prefix cannot improve this comparison. Finite-bank corrections, imperfect calibration, variable costs, and interval conservativeness alter the frontier.

## 4. A useful exact baseline, before elaborate confidence sequences

For binary outcomes, divide tasks into a small number of strata using only available prefix features. Within each stratum, use independent coins with a common audit probability. Conditional on the audited count n, the audited set is uniform without replacement, and the observed success count follows a hypergeometric law given the finite bank's success count K.

Invert both hypergeometric tails for each stratum and combine bounds with an allocation of the total error probability (the prototype uses a Bonferroni split). The overall mean lies between the population-weighted stratum bounds with at least nominal coverage. This construction does not require the prediction to be correct, and it becomes exact at a census.

Limitations: fixed strata and fixed horizon; binary outcomes; equal audit probability within each stratum; conservative simultaneous bounds when there are many strata. It does not automatically handle continuously varying probabilities, adaptive stratum redefinition based on revealed labels, or repeated looks. The accompanying point estimate can be the augmented estimator above; the interval is obtained by test inversion and need not be centered on that point estimate.

This is a strong simple baseline precisely because it can handle rare errors without an asymptotic approximation. Improvements must be measured against it, rather than only against naive normal intervals.

**11 October follow-up:** the public replay showed that adding separate
Bonferroni bounds wastes substantial width, even with only two strata. A
standard joint Neyman construction improves this: for each candidate pair
\((K_1,K_2)\), enumerate the joint hypergeometric observation law, reject the
least likely outcomes by likelihood ratio to the unrestricted maximum
likelihood, and accept boundary ties so rejection probability is at most 0.05.
Invert the accepted pairs and project onto \((K_1+K_2)/N\), taking the interval
hull. The projection covers whenever the full pair is covered. Historical
partitions and sample sizes must be fixed before current labels are observed.

For two 250-task strata and 50 observations each, an exhaustive independent
combinatorial audit of all 63,001 possible count pairs gives minimum projected
coverage 95.0217%. Exact expected full widths across eleven held-out SWE targets
are 15.435 points, versus 16.281 for exact SRS and 20.059 for two Bonferroni
strata; eight targets benefit. Numerical guards, rational tiny-bank tests, and
the [complete coverage audit](../../experiments/historical-replay/results/2026-10-11-joint-exact/validation.json)
support the implementation. These modest gains do not establish optimal width,
simultaneous model-comparison validity, stopped-time coverage, or measured live
savings. [Code and exact expectation tables](../../experiments/historical-replay/README.md).

For general bounded outcomes and fixed independent audit coins, the prototype also implements a Hoeffding interval. Its conservative range bound for a non-census coordinate is \(\max(m_i,1-m_i)/\pi_i\). It is finite-sample valid for the stated fixed design but often too wide to be useful. Neither prototype interval is an anytime-valid confidence sequence.

## 5. Combining task selection and continuation

The user's without-replacement extension is relevant infrastructure, but is not new project territory. To show how the two axes fit, consider the simpler with-replacement case.

Before selecting task I, hold a cheap predictor vector g and sample I with predictable probability q(I)>0. After acquiring its prefix, calculate its audited value Z as above. Then

\[
\psi=\frac1N\sum_jg_j+\frac{Z_I-g_I}{Nq(I)}
\]

has the desired conditional bank mean. This nests a trace-based residual correction inside a task-selection correction. It follows from iterated expectation, so the identity alone is not a substantial theoretical contribution.

The important design problem is deciding whether to buy another task's prefix, continue an existing run, or stop evaluating. A without-replacement variant should use the user's established remaining-bank estimator and account correctly for which outcomes are known. One cannot simply delete duplicate samples from a with-replacement estimator or change its denominator.

## 6. Multistage continuation

Suppose checkpoints 0 through K reveal increasing histories, with terminal \(m_K=Y\). Checkpoint 0 is always observed. Let S_k indicate reaching checkpoint k, and let P_k be the product of the known continuation probabilities along the realized potential path to k. Under positive predictable random continuation,

\[
Z=m_0+\sum_{k=1}^K\frac{S_k}{P_k}(m_k-m_{k-1})
\]

is unbiased by randomized telescoping. Predictors must use only information available at their checkpoints; continued trajectories must preserve the original policy. This has antecedents in randomized multilevel/debiasing estimators.

The difficulty is weight growth: a per-stage floor \(\varepsilon\) permits total inclusion probability as small as \(\varepsilon^K\). Arbitrarily frequent stop decisions can be statistically disastrous. Start with one checkpoint, then two; consider bounds on total inclusion probability or a dedicated full-run audit stream. An ambitious result would optimize information gained per checkpoint while controlling these weights and establishing useful sequential coverage.

## 7. Sequential validity and asynchronous execution

Predictors and sampling policies may adapt to earlier observed results, but inference must use their logged, predictable probabilities. Fitting the predictor on held-out final labels and then claiming an online martingale argument is invalid. Cross-fitting can support a retrospective estimator under an appropriate proof; it does not make future information available to an actual scheduler.

Repeatedly examining a fixed-n Wald interval and stopping when it is narrow is not a valid substitute for a confidence sequence. For anytime claims, specify the filtration, the conditional target, the allowed range or variance process, and how cost/time stopping enters the argument. A lower probability bound protects identifiability but may make generic bounds very wide.

Asynchrony adds a separate selection problem: fast-completing outcomes may differ systematically from pending outcomes. Taking a mean of whatever has finished by the stopping time can be biased. A first implementation should dispatch randomized batches, wait for all required outcomes in each batch, and count all in-flight expense. More aggressive scheduling needs a delayed-feedback proof and explicit treatment of pending/censored work.

**Exact check, 11 October 2026:** consider six fixed tasks with labels
(0,0,0,1,1,1) and completion times (1,2,3,4,5,6). Select three uniformly.
Averaging all three gives expectation 0.5. Averaging only the first two to finish
gives **0.275**, even though initial selection was perfectly randomized. The
[20-subset enumeration](../../experiments/small-bank-planning/results/2026-10-11/completion_order.json)
isolates this bias without simulation noise. Durations are synthetic.

A statistical batch need not force a resource scheduler to idle. A frozen plan
can feed a shared work queue continuously, while reports require all planned
outcomes and preserve the original draw probabilities. Adapting the next plan
after a completed cohort is a separate decision from filling worker slots.
Stopping after fast results, cancelling pending tasks based on those results,
or replacing failed infrastructure attempts requires additional inference and
outcome rules; a count of completed jobs is not an inclusion probability.

## 8. What a long trace can and cannot identify

An elementary random-effects illustration is

\[
X_t=\theta+U_{\mathrm{task}}+\epsilon_t,\qquad
\operatorname{Var}(\bar X)=\sigma_U^2+\sigma_\epsilon^2/T.
\]

For exchangeable pairwise correlation \(\rho\), the usual effective sample size is \(T/[1+(T-1)\rho]\). With a task-level shared component, more within-task observations do not remove between-task uncertainty. This is an illustration under assumptions, not an estimate that can be recovered from one arbitrary token sequence.

Dependence does not make all trace information useless: martingale observations, known randomized transitions, and repeated externally verified probes can support inference. But fluent tokens are not correctness labels, visited states are selected by the agent, and copied context is not a fresh sample.

For a controlled checkpoint intervention, define a distribution D over pre-intervention task states and target

\[
\tau_D=\mathbb E_{s\sim D}[Y_s(1)-Y_s(0)].
\]

Randomize treatment at sampled states, preserve the entire necessary state, and use a common verifier and budget. Cluster inference by parent task/trajectory; account for repeated checkpoint selection. This identifies the intervention effect on D, not average success on new tasks. If a compressed-memory branch loses information unavailable to the control, that is part of the defined intervention, not a neutral replay.

AIVAT-style control variates offer another route when transition/action probabilities and appropriate conditional expectations are known. An LLM logprob at the sampled token alone is not the expected value over all counterfactual agent actions. Black-box tools and unknown environment dynamics make direct transplantation nontrivial.
