# Annotated literature and evidence register

Updated 12 October 2026 for FAQ implementation fidelity and matched PPI comparisons; other entries retain their earlier reading depth. Notes are paraphrases; mathematical extensions and critiques elsewhere in this workspace are our analysis. “Read” does not imply independent reproduction. Mutable downloads are cached with hashes. The survey is substantial but not exhaustive, especially for work appearing during 2026.

## Direct overlap: read these first

### L01 — Efficient Evaluation of LLM Performance with Statistical Guarantees (FAQ)

Skyler Wu, Yash Nair, Emmanuel J. Candès. [arXiv:2601.20251v3](https://arxiv.org/abs/2601.20251v3), May 2026 revision. [Code](https://github.com/skbwu/efficiently-evaluating-llms).

**Reading depth:** main methods, assumptions, selected proofs including A.5, experiments, and key implementation paths. Cached PDF, text, HTML, pinned code.

**Contribution:** a historical model–question factor model informs adaptive question selection, while prediction-assisted importance correction protects score estimation from predictor misspecification. Fixed-budget unbiasedness and an asymptotic normality result support its intervals under stated conditions. Reported gains come from large static response matrices, with sampling with replacement.

**Why it matters:** separates prediction quality from estimator validity. The active-learning versus variance-reduction tradeoff is more subtle than selecting hard questions.

**Project implications:** questions drawn, distinct labels purchased, API executions, and dollars are different units. Agent reruns introduce stochastic outcomes; small task banks and weak history may weaken efficiency. Its cold-start transfer experiments should not be ignored. User's work with Skyler already extends sampling without replacement. An interpretation-sensitive oracle-policy question is recorded [privately](faq-oracle-check.md); it does not invalidate the main design-based unbiasedness argument.

**Implementation fidelity, 12 October:** the SWE replay retains FAQ's factor model, prior, Laplace updates, hybrid policy, correction, and Eq. 9. Ten-label feedback, rank-two prescribed settings, cross-sectional agent histories, a matched fixed-draw comparator, numerical fallback details, and added interval diagnostics distinguish this adaptation from a reproduction of the tuned paper experiment. [Component-level audit and PPI relationship](faq-oracle-check.md#10-what-the-implementation-retains-from-faq-and-how-ppi-fits).

### L02 — EarlyEval: Cheaper Agent Evaluation via Early Outcome Prediction

Yuling Shi, Zhensu Sun, Junsen Dong, Chengcheng Wan, David Lo, Xiaodong Gu. [arXiv:2609.02783v1](https://arxiv.org/abs/2609.02783v1). [Code](https://github.com/inphotoo/earlyeval).

**Reading depth:** full main method/experimental discussion and released code/README; not every supplementary calculation reproduced. Cached paper and pinned code.

**Contribution:** predicts success/failure from partial traces, using separate classifiers and calibrated decision thresholds to halt selected evaluations. Tests SWE-bench Verified, Terminal-Bench, and Toolathlon, including held-out agent configurations and stronger generalization settings for Terminal-Bench.

**Overlap:** directly occupies “predict long-run outcome early.” A proposed project cannot claim that idea as new. The inspected method emphasizes empirical outcome/score/rank accuracy; it does not establish the desired model-free score interval for arbitrary distribution shifts.

**Reproduction trap:** the released smoke CSV uses real IDs/labels/lengths but illustrative probability curves. It is not an empirical outcome-prediction benchmark. Full features, trained predictors, and paper predictions are not bundled in the inspected code-only release. Obtain or rebuild them before an efficacy comparison.

### L03 — Active Statistical Inference

Tijana Zrnic and Emmanuel J. Candès. ICML 2024, [PMLR 235](https://proceedings.mlr.press/v235/zrnic24a.html).

**Reading depth:** estimator, variance/allocation framework, and sequential formulation; PDF cached.

**Contribution:** selectively collect labels using predictions, then correct prediction error with randomized inverse-probability terms. Adaptive labeling can improve inference without assuming the prediction model is exactly right.

**Why it matters:** the proposed one-checkpoint agent estimator is an application of this machinery. It would be misleading to present random continuation plus residual correction as an entirely new statistical invention. Agent prefixes add costly, evolving covariates and execution constraints, which must create the actual research contribution.

### L04 — Robust Sampling for Active Statistical Inference

Puheng Li, Tijana Zrnic, Emmanuel J. Candès. [arXiv:2511.08991](https://arxiv.org/abs/2511.08991).

**Reading depth:** abstract and main robust sampling formulation/results; not every proof checked. PDF cached.

**Contribution:** addresses unreliable uncertainty estimates through robust sampling policies rather than blindly trusting uncertainty-guided acquisition.

**Why it matters:** distribution shift is central for new agents/scaffolds. Compare against robust allocation, not only an unprotected uncertainty policy. A guarantee in its sampling model does not automatically include the cost of acquiring every agent prefix or provide a finite-bank, anytime guarantee for a new controller.

### L05 — CollabEval: Statistically Efficient Collaborative Model Evaluation via Matrix Completion

Adam Fisch, Daniel Deutsch, Joshua Maynez, Alekh Agarwal, Jonathan Berant, William Cohen, Amir Globerson, Jacob Eisenstein. [arXiv:2607.05046v1](https://arxiv.org/abs/2607.05046v1).

**Reading depth:** main framework and inferential/pairwise discussion; PDF cached.

**Contribution:** matrix completion of historical model–prompt scores combined with prediction-powered and cross-fitted inference; also considers joint/pairwise comparisons.

**Why it matters:** a project on agent-version regression should estimate score differences directly and compare against historical-score control variates. “Use low rank historical scores plus valid intervals” is already occupied. Historical matrices, held-out family structure, and asymptotic validity assumptions remain important constraints.

### L06 — Knowing When to Stop: Bayesian Optimal Stopping for LLM Evaluations

Toby D. Pilditch. [arXiv:2608.14425v1](https://arxiv.org/abs/2608.14425v1). [optstop code](https://github.com/UKGovernmentBEIS/optstop).

**Reading depth:** abstract, introduction, method overview; no code reproduction. PDF cached.

**Contribution:** hierarchical Bayesian precision-based allocation/stopping across evaluation items and repeated attempts, with an evaluation-framework integration.

**Why it matters:** practical sequential evaluation is not empty territory, and repeated agent attempts deserve their own baseline. Posterior uncertainty under a hierarchical model and model-free frequentist coverage are different guarantees. Do not describe this paper as solving prefix censoring unless a more detailed inspection establishes that.

## Related efficiency and inference foundations

### L07 — tinyBenchmarks: evaluating LLMs with fewer examples

Felipe Maia Polo and coauthors. [arXiv:2402.14992](https://arxiv.org/abs/2402.14992).

**Reading depth:** abstract and approach overview; PDF cached. Uses model/item structure to construct compact evaluations and estimate broader performance. It motivates a strong cheap baseline, but selecting a representative small set and guaranteeing a score under drift are separate goals. A full reproduction is outside this pass.

### L08 — Prediction-Powered Inference

Anastasios N. Angelopoulos, Stephen Bates, Clara Fannjiang, Michael I. Jordan, Tijana Zrnic. [arXiv:2301.09633](https://arxiv.org/abs/2301.09633).

**Reading depth, updated 11 October:** cached v4 PDF/text; mean-estimation warmup, main rectifier theorem, distinction between nonasymptotic and normal-approximation variants. The mean estimator adds a labeled prediction-error correction to an unlabeled prediction average. A valid confidence set for each component can produce a finite-sample valid combined set; a normal approximation is only one choice. The paper explicitly connects mean estimation to classical model-assisted survey estimation. The agent project must specify finite-bank sampling, predictor training, and cost semantics rather than treating correction itself as new. [Source hashes](../sources/faq-ppi-exploration-2026-10-11.json).

### L09 — Time-uniform, nonparametric, nonasymptotic confidence sequences

Steven R. Howard, Aaditya Ramdas, Jon McAuliffe, Jasjeet Sekhon. [arXiv:1810.08240](https://arxiv.org/abs/1810.08240).

**Reading depth:** introduction and core framework; PDF cached. Confidence sequences give coverage simultaneously over observation times under specified stochastic conditions. They are the right language for honest evidence-based stopping. Applying a named CS formula is not enough: the agent estimator's filtration, weight bounds, variance process, and delayed outcomes must satisfy the construction's assumptions.

### L10 — Confidence sequences for sampling without replacement

Ian Waudby-Smith and Aaditya Ramdas. [arXiv:2006.04347](https://arxiv.org/abs/2006.04347), cached v4.

**Reading depth:** introduction and finite-population setup; PDF cached. Provides time-uniform finite-population inference that exploits sampling without replacement. Relevant to the user's prior extension and census behavior. Uniform random-order results do not transfer automatically to arbitrary adaptively weighted task sampling or multistage trace censoring.

### L11 — Efficient Benchmarking in Production: A Study of an Evolving LLM Agent

Yining She and Lei Lin. [arXiv:2609.21267v1](https://arxiv.org/abs/2609.21267v1).

**Reading depth:** main empirical setup and conclusions; PDF cached. Studies chronological evaluation of an evolving production agent; its historical run bank enables recurrent evaluation. A simpler difficulty-stratified method was attractive operationally despite adaptive alternatives. This is an important warning that a tiny statistical gain may not justify maintenance complexity. Chronological holdouts and simple stratification belong in the proposed experiment.

### L12 — Fail-Fast, Restart-Smart: Early Failure Prediction and Restart for SWE Agentic Tasks

Chenyu Wang and coauthors. [arXiv:2608.03222v1](https://arxiv.org/abs/2608.03222v1).

**Reading depth:** abstract and main method discussion; PDF cached. Predicts failure and uses stopping/restarting to improve execution efficiency. This is relevant to useful prefix signals, but restarting changes the agent's policy. Improving task-solving cost and estimating the score of an unchanged full-budget agent are distinct problems; a restart policy must be evaluated as its own agent.

## Can a trace yield more statistical information?

### L13 — AIVAT: A New Variance Reduction Technique for Agent Evaluation in Imperfect Information Games

Neil Burch, Martin Schmid, Matej Moravčík, Michael Bowling. [arXiv:1612.06915](https://arxiv.org/abs/1612.06915).

**Reading depth:** main estimator idea and assumptions; PDF cached. Uses known chance/strategy information and value heuristics to construct mean-zero corrections, extracting more precise performance information from game trajectories. This is an essential precedent for the third project direction. General LLM agents do not automatically supply the required action probabilities and counterfactual value expectations; a sampled token logprob is not sufficient.

### L14 — AV-AIVAT: 74× Cheaper Agent Evaluation with Certified Anytime-Valid Stopping in Imperfect-Information Games

Boning Li, Yu Chen, Longbo Huang. [arXiv:2608.06362v1](https://arxiv.org/abs/2608.06362v1).

**Reading depth:** main method, exact/asymptotic distinction, and empirical tables; PDF cached. Combines trajectory control variates with sequential uncertainty and stopping. Its headline speedup uses an asymptotic confidence sequence; the inspected exact nonasymptotic configuration can be much more conservative. Do not cite the headline as a universal finite-sample guarantee or directly portable LLM-agent result. It is nonetheless very close conceptual prior art for trace-based variance reduction plus stopping.

### L15 — Heuristic Pathologies and Further Variance Reduction via Uncertainty Propagation in the AIVAT Family of Techniques

Juho Kim and Tuomas Sandholm. [arXiv:2605.14261](https://arxiv.org/abs/2605.14261).

**Reading depth:** abstract only, not locally cached. Raises problems with heuristic fitting and reported variance reduction, including reuse of evaluation data. Relevant warning for learned trace control variates. Before citing specific theorem or effect-size claims, read the full paper and verify its assumptions; no such detailed claim is used here.

### L16 — Doubly Robust Off-policy Value Evaluation for Reinforcement Learning

Nan Jiang and Lihong Li. [arXiv:1511.03722](https://arxiv.org/abs/1511.03722).

**Reading depth:** abstract and estimator connection; PDF cached. Combines model-based value estimates with importance corrections in sequential decision problems. Relevant mathematical background, but off-policy evaluation changes the policy being evaluated, whereas randomized continuation primarily changes which outcomes are observed. Long products of action likelihood ratios are a different—and often harder—problem than one audit probability.

### L17 — Unbiased Estimation with Square Root Convergence for SDE Models

Chang-han Rhee and Peter W. Glynn. Operations Research, 2015. [Author-hosted paper](https://web.stanford.edu/~glynn/papers/2015/RheeG15.pdf).

**Reading depth:** abstract and randomized telescoping connection; PDF cached. Provides an antecedent for unbiased estimation through randomly truncated multilevel corrections. It motivates the form of a multistage prefix estimator but does not automatically supply an optimal continuation policy or usable interval for agent traces.

### L18 — Benchmarking the Residual: What Long-Horizon Evaluations Add Beyond Matched Short-Task Performance

Chao Peng, Zhiheng Lyu, Peijie Dong, Hande Dong, Qiang Lin. [arXiv:2607.27283v1](https://arxiv.org/abs/2607.27283v1).

**Reading depth:** abstract/introduction and proposed baseline; PDF cached. Argues that long-task failures should be compared with matched shorter-stage performance, since ordinary local errors compound even without a special long-horizon deficit. Highly relevant to Ludwig's question. A residual beyond a matched baseline is not automatically a causal diagnosis; state selection, task difficulty, feedback, and interventions must be controlled.

## Benchmarks, data, and engineering sources

### L19 — Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces

[arXiv:2601.11868](https://arxiv.org/abs/2601.11868), [project](https://www.tbench.ai/).

**Reading depth:** benchmark overview and Harbor relationship; PDF cached, not every task audited. Terminal-Bench 2.0's 89 tasks make small-bank behavior relevant. The model, scaffold, environment, task definition, and verifier jointly determine measured performance. Do not infer stochastic success probabilities or population generalization from a single result per task.

### L20 — Long-Horizon-Terminal-Bench: Testing the Limits of Agents on Long-Horizon Terminal Tasks with Dense Reward-Based Grading

Zongxia Li and coauthors. [arXiv:2607.08964](https://arxiv.org/abs/2607.08964), [repository](https://github.com/zli12321/LHTB).

**Reading depth:** paper overview, live project page, repository and modified Harbor README. Cached paper is v1; later paper/live-page numbers may differ. Describes 46 tasks and dense grading components. Useful for testing intermediate information, but dense final grading does not automatically mean cheap, passive, online prefix labels. The current repository's continuation-after-verifier-rejection behavior must be pinned and preserved; using stock Harbor without its flag can change the task protocol.

### L21 — METR task horizons and metrics of ability

[Measuring AI Ability to Complete Long Tasks](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/); [Metrics of Model Ability](https://metr.org/notes/2026-07-24-metrics-of-model-ability/).

**Reading depth:** primary explanations, not an independent reanalysis. Useful for target definition and hierarchical uncertainty. Human task duration is a difficulty/horizon measure, not the wall-clock time for which an agent runs. Bootstrapping many correlated token steps does not reproduce task/family/run uncertainty. Be explicit which “long” the project studies.

### L22 — Tracebench public trajectory corpus

[Contextbench/Tracebench](https://huggingface.co/datasets/Contextbench/Tracebench).

**Inspection depth:** full manifest and card downloaded; two purposively chosen Terminus2 raw archives inspected structurally. The 3,316-row full manifest is a promising replay starting point. The verified split selects error patterns and cannot be treated as a representative benchmark bank. Two sampled archives contain legacy episode logs, not ready-made ATIF. Future-derived annotations are not legal prefix features. See [data audit](experiments-and-data.md).

### L23 — SWE-bench public evaluation artifacts

[Official experiments repository](https://github.com/SWE-bench/experiments); [community trajectory collection](https://huggingface.co/datasets/tarsur385/swebench-verified-trajectories).

**Inspection depth:** three official 500-task result/cost files downloaded; community card inspected, full community corpus not downloaded. Official summaries supply trustworthy starting identifiers and historical reported costs, but not per-prefix costs by themselves. Raw traces still require model/scaffold/version alignment, selection and license checks, and honest train/test separation. Marin's [project page](https://openathena.ai/projects/marin/) establishes relevant open model infrastructure, not a confirmed compatible trajectory bank.

### L24 — PPI++: Efficient Prediction-Powered Inference

Anastasios N. Angelopoulos, John C. Duchi, Tijana Zrnic. [arXiv:2311.01453v2](https://arxiv.org/abs/2311.01453v2), 26 March 2024 revision.

**Reading depth, 11 October:** mean specialization, asymptotic interval theorem, Section 6 power tuning; PDF/text cached. It weights prediction assistance and estimates an efficient weight instead of always trusting predictions fully. The dominance result is asymptotic, not a guarantee for an arbitrary tiny sample. For our fixed bank, known prediction means eliminate the independent-unlabeled-sample variance term. Historical weight tuning is a useful baseline; same-target tuning needs its own validity argument. [Derived finite-bank formulas and exact checks](faq-oracle-check.md#4-ppi-suggests-power-tuning-with-a-different-finite-bank-formula).

### L25 — Cross-Prediction-Powered Inference

Tijana Zrnic, Emmanuel J. Candès. [arXiv:2309.16598v3](https://arxiv.org/abs/2309.16598v3), 28 February 2024 revision; PNAS 2024.

**Reading depth, 11 October:** mean estimator and unbiasedness, prediction-stability assumption, mean CLT; PDF/text cached. Training excludes the labeled fold used for correction. The original independent-unlabeled-sample geometry and stability condition matter. It does not automatically validate a predictor trained during adaptive task selection. Our exact finite-bank transplantation example and a conditional remainder correction are documented [separately](faq-oracle-check.md#5-cross-ppi-handles-training-reuse-but-its-original-sample-geometry-matters), without disputing the original theorem.

**Finite-bank distinction, 12 October:** independent with-replacement draw folds each correct over the entire task bank and support exact unbiased cross-fitted mean estimation, even when task IDs repeat. This differs from the distinct-task-fold counterexample above. Opposite-fold scalar calibration is a limited cross-fitting comparator, not the paper's full model-training experiment; fold dependence prevents treating pooled residual sample variance as automatically exact. [Derivation and conservative interval options](faq-oracle-check.md#10-what-the-implementation-retains-from-faq-and-how-ppi-fits).

PPI-family PDF versions, content hashes, retrieval date, and FAQ source commit are in the [11 October source register](../sources/faq-ppi-exploration-2026-10-11.json).

## Additional leads, not yet adopted as evidence

- [A Survey on Active Feature Acquisition Strategies](https://www.ijcai.org/proceedings/2026/860), Linus Aronsson, Arman Rahbar, Morteza Haghir Chehreghani: costed acquisition of evolving covariates is relevant prior art. Abstract inspected; the survey does not itself establish an agent-specific inference result.
- [Relay generalization](https://arxiv.org/abs/2304.13424): evaluating policies from intermediate states may overlap a checkpoint-intervention project. Search abstract inspected; full comparison remains to be done.

## How to maintain this register

Add a stable identifier, original URL, version/retrieval date, reading depth, a short paraphrase, what is actually new, assumptions, available artifacts, and how it changes the project decision. Distinguish an author-reported result, a locally reproduced result, and our inference. Keep source PDFs and raw data in the cache; commit small metadata and derived results. Do not upgrade an abstract-only lead into a theorem-level citation without reading it.
