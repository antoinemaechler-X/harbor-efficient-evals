# Research brief: where a worthwhile project could be

## Direction revised with the user, 9 October 2026

The proposal now centers on a Harbor option for cheaper repeated benchmark
evaluation using historical task outcomes. FAQ is the primary method;
tinyBenchmarks-style selection and other methods are alternatives, while
EarlyEval-style within-run stopping is a longer-term goal. The intended deliverables are a tested
Harbor integration, a real upstream PR, and a rigorous comparison of cost versus
score error and uncertainty. PR acceptance is outside the project's control.
This supersedes the prefix-first recommendation below; retain that analysis as
background for longer-term work.

In the subsequent proposal revision, the user clarified that the central
contribution is a concrete open-source Harbor implementation and upstream
PR, starting with FAQ. The latest clarification is to lay foundations for
integrating and scaling efficient-evaluation research in production workflows,
not to promise a generic interface that makes arbitrary methods easy to add. The user corrected the benchmark focus to Terminal-Bench 4.0, with
Terminal-Bench-Science and other Harbor agent benchmarks as candidates.
The applications remain checkpoint tracking and model/scaffold regression
detection. The proposal now emphasizes batching, cold starts, repeated attempts,
cost variation, and uncertainty rather than reproducing the FAQ derivation. Historical-data acquisition is ordered
Marin/Snowball, OpenThoughts, then additional public outcome banks; controlled
own runs complement these sources. This is a plan, not a launch authorization
or completed benchmark evidence. The user describes the foundation as a
year-long collaboration involving Antoine Maechler, Skyler Wu, and Emmanuel
Candès; no new statistical-method novelty is claimed.

The motivating deployment is repeated evaluation of successive agent or RL
checkpoints on the same benchmark. Prefer chronological historical/current
splits; recipe variants can test held-out-model transfer but cannot establish
temporal performance. Start with fixed evaluation budgets; precision-triggered
stopping needs separately justified sequential inference. Existing work with
Skyler on sampling without replacement is prior work, not a new contribution.

The [data assessment](evaluation-data-sources.md) identifies Snowball Harbor
checkpoint outcome exports as the preferred lead, OpenThoughts variants as a
conditional fallback after timeout/protocol reconciliation, and Delphi math
outcomes as an importer/statistical pilot. No new data access or paid runs were
authorized by this proposal discussion. The [course requirements](https://cs329z.stanford.edu/project.html),
checked 9 October, require a 1–2 page ICLR-format proposal, references, and an
AI-use disclosure. The [LaTeX proposal](../proposal/cs329z-proposal.tex) now lists
Michael Li and Antoine Maechler (from the supplied teammate draft), centers FAQ,
and cites PPI/active statistical inference while emphasizing the practical
statistical challenges of batching, cold starts, and repeated attempts. Own
bounded evaluations complement historical sources; no new runs were launched.
Collaborator data access and the final live-evaluation budget remain open.
The course-linked ICLR style is embedded for standalone compilation; its
[source hash](../sources/proposal-template.json) is recorded.

## Earlier prefix-first research recommendation

**Recommendation:** pursue *statistically valid evaluation from partially executed agent runs*, with a modest first system and an explicit test of whether early trace information pays for its own acquisition. This is a stronger fit to the user's mathematical strengths than a new outcome predictor, and a more plausible first Harbor contribution than general-purpose execution checkpointing.

This is a provisional research direction, not a claim of a new theorem or demonstrated savings. The basic estimator already exists in active statistical inference. The meaningful contribution must be sharper sequential design and useful evidence about realistic agent evaluation.

## How the three original ideas compare

| Direction | What is already established | Remaining opportunity | Main obstacle | Assessment |
|---|---|---|---|---|
| Fewer completed evaluations | FAQ; tinyBenchmarks; CollabEval; sequential precision stopping | Unequal costs, repeated stochastic runs, paired agent regressions, practical cold starts | Strong prior art; user already covered without-replacement sampling | Valuable baseline and possible fallback |
| Finish only selected long runs | EarlyEval predicts final outcomes from prefixes | Preserve the original full-budget score target with randomized audits and useful uncertainty; pay for prefix acquisition explicitly | Rare residual errors, distribution shift, small task banks, runtime integration | Best initial research direction |
| More information from a few long tasks | Process diagnostics, control variates, dense benchmarks, matched short-task analyses | Randomized interventions at sampled states; estimands for conditional recoverability and memory degradation | Tokens are not independently labeled tasks; state restoration and external generalization | Most ambitious alternative; narrower claims needed |

Relevant primary sources: [FAQ](https://arxiv.org/abs/2601.20251), [EarlyEval](https://arxiv.org/abs/2609.02783), [Active Statistical Inference](https://proceedings.mlr.press/v235/zrnic24a.html), [CollabEval](https://arxiv.org/abs/2607.05046), [AV-AIVAT](https://arxiv.org/abs/2608.06362). The [literature notes](literature.md) distinguish inspected results from leads.

## The recommended question

> At a given cost and a stated confidence requirement, can partial agent traces reduce the cost of estimating a fixed benchmark score or detecting an agent regression, relative to evaluating fewer tasks fully?

The comparison must include the cost of producing every prefix, prediction, verification, sandbox setup, and cancellation. A reduction in average trajectory length is insufficient evidence of statistical efficiency.

For one checkpoint, predict a full-run outcome (m_i) from the available prefix. Randomly continue the run with known probability (pi_i>0). If continued, observe the original full-budget outcome (Y_i). Use

\[
\widehat\mu=\frac1N\sum_i\left[m_i+\frac{R_i}{\pi_i}(Y_i-m_i)\right].
\]

The correction is unbiased under the stated sampling design even if the predictor is wrong. Its variance can nevertheless be large; finite-sample uncertainty is a separate problem. This is a classical augmented inverse-probability estimator, not the research novelty.

What makes the agent setting interesting is that the covariate—the prefix—must itself be generated at substantial cost. We choose both **how long to observe** and **which observations to complete**. Continuing a run also reveals a more informative future prefix, making a multistage design possible but statistically and operationally harder.

Potential research contributions, in descending order of initial feasibility:

1. A cost-aware one- or two-checkpoint design that retains useful coverage on small finite banks and under held-out agent/scaffold shifts.
2. A principled choice of prefix length versus number of full runs, including a measurable region where early prediction cannot pay off.
3. Sequentially valid inference and stopping with bounded audit weights, explicit pending work, and stochastic repeats. Fixed-budget validity should come first.
4. Paired estimation of score changes between agent versions, allocating computation to uncertain differences rather than independently estimating two absolute scores.

Simply adding inverse-probability weights to EarlyEval would probably be too thin as a statistical paper. A careful benchmark of this design, a genuinely useful uncertainty method, and a maintained Harbor interface together could be substantial. The project should make that distinction explicit from its proposal onward.

## What the first calculations say

The local simulations are **synthetic**, with 10,000 audit repetitions for each fixed task bank. They are falsification checks, not evidence of real agent savings.

At (N=500), spending an expected 32.5% of full-bank cost—10% prefix cost for every task and continuation probability 25%—gave:

| Synthetic situation | Randomized-audit RMSE | Uniform full-run RMSE | Audit normal-CI coverage | Exact stratified audit mean width | Exact uniform mean width |
|---|---:|---:|---:|---:|---:|
| Informative early prediction | 0.0108 | 0.0318 | 86.9% | 0.0854 | 0.1297 |
| Uninformative prediction | 0.0387 | 0.0324 | 95.1% | 0.1559 | 0.1298 |
| Shifted, overconfident predictor | 0.0448 | 0.0271 | 94.6% | 0.1728 | 0.1076 |
| Rare successes | 0.0122 | 0.0100 | 83.7% | 0.0528 | 0.0430 |

Intervals nominally target 95%. The exact stratified construction is a classical hypergeometric baseline with a union bound across strata; it uses the same audit labels and has finite-bank coverage under its design. Coverage here was 95.97–100%, but conservativeness varies. The uncorrected prediction-replacement estimator was biased upward by about **24.5 percentage points** in the shifted scenario. These are deliberately constructed cases, not estimates of EarlyEval's empirical error.

The important finding is not that one method wins. Cheap, sufficiently informative prefixes can help; weak or shifted prefixes can make fully executing fewer tasks preferable. Exact coverage is achievable in a restricted binary stratified setting, so a proposed sophisticated method must beat that baseline too.

**The smaller bank is a stronger warning.** At N=89 in the informative case, the audited point estimate has RMSE .0273 versus .0786 for uniform full runs, but the exact stratified interval has mean width .3152 versus .3123 for uniform sampling: essentially no precision gain. The audit's normal interval covers only 43.1% of the time. Thus an appealing variance reduction does not automatically translate into cheaper, useful finite-sample inference on a Terminal-Bench-sized bank. This result makes the first empirical/theoretical go/no-go test more important, not less.

## Harbor's role

Harbor executes reproducible agent–task trials, provisions environments, invokes verifiers, and stores results and trajectories. It is not itself a learned evaluator. Its [ATIF format](https://docs.harborframework.com/agents/atif) and [plugin mechanism](https://docs.harborframework.com/plugins/custom-plugins) provide useful foundations.

The first contribution can be a sidecar package that reads Harbor jobs, validates available cost and prefix information, replays randomized evaluation policies, and produces statistical reports. An online contribution then needs an explicit progress signal and intentional-censoring semantics. It must never silently turn a deliberately stopped run into a failed run in the ordinary benchmark mean.

One checkpoint does not require pausing and restoring a run: decide to let it continue uninterrupted or to stop it. This substantially reduces implementation risk. Arbitrary checkpoint/fork experiments need restored filesystem, process, tool, and agent session state; importing ATIF alone is insufficient. See the [source-based integration plan](harbor-integration.md).

## Taking Ludwig's question seriously

There is no distribution-free route from millions of tokens on one arbitrary task to a precise guarantee about unseen tasks. Two agents can behave identically throughout that task and differently everywhere else. This is an identification problem, not merely a complaint about correlated samples.

The useful reformulation is: **which task-conditional quantities can a long interaction identify, under which assumptions?** Repeated verified decisions, known stochastic transitions, or randomized interventions can carry substantial information. But the target becomes local reliability, a conditional branch effect, or performance over a specified distribution of visited states. Transfer to new tasks needs additional structure and separate validation.

An ambitious alternative project would sample checkpoints along long runs, randomize a controlled intervention (for example, a particular memory-compaction procedure), and compare short branch outcomes under a shared verifier. Its target could be the average effect of that intervention over the sampled state distribution. Repeated branches improve estimation at those states; they do not create independent new tasks. Full-state restoration and careful clustering are the key engineering and statistical challenges. [AIVAT](https://arxiv.org/abs/1612.06915) and [matched short-task residual analysis](https://arxiv.org/abs/2607.27283) are essential comparisons.

## A concrete course-sized plan

**Before the 9 October proposal:** state the fixed-bank target, identify EarlyEval and active inference as direct prior work, include the synthetic counterexamples as motivation, and propose a falsifiable cost/coverage comparison. Do not promise a novel guarantee before deriving one.

**First two weeks:** normalize a coherent subset of public traces; audit prefix timing, costs, task versions, selection, and labels; split by task family and agent/scaffold; implement full-run, stratified, FAQ-style, deterministic early-prediction, and randomized-audit baselines. Do not train a large predictor before checking the achievable cost–information frontier.

**By the 4 November demo:** show a reproducible replay comparison and a small live Harbor job with logged continuation decisions, correct censored-result handling, and measured actual costs. A single supported agent/environment is sufficient to validate semantics. Size live runs after a cost pilot; no cluster allocation has been assumed.

**November to finals:** improve the inference/design only where the data show a bottleneck. Evaluate shift, rare successes, paired differences, small-bank coverage, and operational overhead. Pursue an upstream change only after identifying a small interface that maintainers want.

Proposed go/no-go criteria, not established standards: a ≥20% cost reduction at comparable valid precision on at least two held-out settings, without material coverage loss; a clear account of where it fails; and replay-to-live cost agreement within a predeclared tolerance. A small live pilot validates execution semantics, not a 95% coverage claim by itself.

If prefixes fail this test, the disciplined fallback is **cost-aware paired evaluation of agent changes**, using the same trace/cost infrastructure. Do not rescue the headline by hiding prefix cost or changing the target after observing results.
