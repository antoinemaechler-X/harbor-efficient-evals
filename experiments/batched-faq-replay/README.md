# Batched FAQ replay

CPU / NumPy adaptation of the published FAQ factor fitting, hybrid sampling
policy, and approximate posterior updates, with predictions and probabilities
frozen before each batch. The question is whether feedback after every draw is
useful on a small historical agent bank, compared with batches of 5, 20, or all
100 draws planned beforehand.

Inputs: the separately audited **11 models × 500 SWE-bench task outcomes** in
[historical replay](../historical-replay/README.md). Each target model is held
out from factor training. All labels are fixed retrospective outcomes; duplicate
draws reuse labels. There are no agent calls or cloud jobs.

```bash
python3 -m unittest discover -s experiments/batched-faq-replay -p 'test_*.py'
python3 experiments/batched-faq-replay/batched_faq.py --repetitions 1000 --ablations --schedule-ablation --output /tmp/batched-faq-fresh
```

Requires NumPy 2.3.5; output directories must be empty. The default configuration
uses rank 2, 2,000 AdamW steps, 300 randomizations, and 100 draws/model; the final
command above uses 1,000 paired randomizations and the complete ablations. Settings
are declared in advance, **not the paper's cross-validated hyperparameters**.
This is a small-data algorithm adaptation, not reproduction of published gains.

Authoritative comparisons: [rank 2](results/2026-10-11-rank2-paired-schedule/) and
[rank 4 sensitivity](results/2026-10-11-rank4-paired-schedule/), each with 1,000
paired randomizations, 100 draws/target, and 11 methods/batch settings. They
contain per-target errors, coverage diagnostics, distinct labels, historical cost
proxies, factor diagnostics, and hashes. Seven mathematical/contract tests pass.
The earlier [300-repetition pilot](results/2026-10-11-rank2/) and
[2,000-repetition ablation](results/2026-10-11-rank2-ablations/) are retained;
their earlier RNG layout was not paired across batch sizes.

Ordinary `faq_batch` freezes both predictor and governor schedules at the batch
start. `faq_batch_scheduled_governors` keeps the factor state frozen while
advancing the original draw-index schedule, separating these two effects.
Frozen/adaptive prediction with uniform proposals are additional baselines.
Both reported normal intervals are asymptotic diagnostics. Interpretation is
recorded in [experiment notes](../../research/notes/experiments-and-data.md).

Upstream code: [FAQ commit 10f05caa](https://github.com/skbwu/efficiently-evaluating-llms/tree/10f05caa56ee553f2a3e31195a7313e13922a71b),
Apache 2.0. See [LICENSE](LICENSE) and the modified-file notice in the source.
