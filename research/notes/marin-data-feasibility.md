> **Correction from deeper archive inspection (2026-10-08):** The five-model Stage-E bank is not the limit of public Delphi evaluation data. I downloaded and inspected the [full Delphi archive](https://huggingface.co/datasets/penfever/delphi-rl-scaling-laws-6279-evals), pinned at `39739677eab9c8532bd9e91338b24e9e37d4e03d`. Its `pass_at_k_sft_evals` directory includes nine Delphi **pretrained base endpoints**, each evaluated on GSM8K (1,319 items), MATH500 (500), and AIME24 (30). Every item has `n=128`, 128 extracted answers, and a success count `c`; GSM8K also has `c_flex`. These are extracted-answer/count records, not full reasoning traces or explicit per-attempt correctness labels. The nine models span 447M–9.7B parameters and are different training scales, not successive checkpoints of one run. The [author’s nine-base-model grid](https://github.com/marin-community/marin/issues/6279#issuecomment-4792114956) explains the protocol and poor base-model formatting/accuracy. The [archive release comment](https://github.com/marin-community/marin/issues/6279#issuecomment-4755875826) links the artifacts. Local verification: `research/cache/marin-audit/delphi-base-verified.json` and `delphi-full-audit.json`.
>
> Across base, midtrained and external baseline models, I counted 24 GSM8K model directories, 23 MATH500, and 27 AIME24; these are heterogeneous banks. The advertised 54-model SFT grid does not establish 54 complete raw per-item datasets. The separate [five-model Stage-E study](https://github.com/marin-community/marin/issues/6279#issuecomment-5032112220) is one 25B SFT baseline and four RL variants, not pretraining history.
>
> A dense same-run pretraining checkpoint × question matrix remains **unverified**, not proven unavailable. [Historical evaluation code](https://github.com/marin-community/marin/blob/259ac2dae0aac369374b4bf138be767d1bb5a3b3/experiments/exp1337_eval_suite.py) selects latest checkpoints. Luke Lee’s [Harbor study](https://github.com/marin-community/marin/issues/9225) is separate from the Delphi release. I additionally inspected its linked figure/config gist and experiment writeups: public files include figures, aggregate tables, configs and `task_splits.tsv`; I did not find a full trial-outcome/trajectory archive in those links. The issue says job directories and traces are on JSC Jupiter and offers to attach trials. This does not establish a policy or motive for withholding data.

# Marin historical evaluation data: feasibility audit

Audited 8 October 2026 Pacific / 9 October UTC. Scope: public Marin, Open Athena, contributor GitHub records, Hugging Face releases, and current evaluation source documentation. Discord access timed out; no Discord messages were inspected or sent. This is a broad source inventory and selected file-level audit, not a census of private buckets or every community upload.

## Decision

Marin is a credible case study. Harbor use and repeated post-training evaluations are confirmed. Public data already supports pilot work, but the strongest longitudinal Harbor campaign still needs a release of the underlying trial directories. A broad, ready-made pretraining MMLU checkpoint-by-question matrix was not established.

The relevant paper is [Efficient Evaluation of LLM Performance with Statistical Guarantees](https://arxiv.org/abs/2601.20251), by Skyler Wu, Yash Nair, and Emmanuel Candès. Historical per-item outcomes, rather than aggregate benchmark scores alone, are the important input. No savings or coverage experiment was performed in the original 8 October audit; a separate replay was completed on 11 October below.

### Completed offline follow-up, 11 October 2026

The five-model binary GSM8K bank now has a [reproducible historical-only replay](../../experiments/historical-replay/report.md). Frozen prediction plus unbiased finite-population residual correction yields median exact variance ratio **0.182** versus uniform sampling across the five held-out arms. At 100 observed tasks, mean normal-interval coverage is **94.62%**, with **3.61 percentage-point** mean half-width versus uniform's 8.53. Conservative bounds are much wider, so this does not establish statistically guaranteed or real-world savings. Five related model arms remain a small pilot; the result is not adaptive FAQ reproduction.

The cached full pass@128 archive was also re-audited: **17 complete GSM8K columns** (nine base, eight midtrained) share recorded sampling/context settings. Every gold sequence matches the separate Stage-E document-order anchor and flexible counts match aggregate pass@1, but count files lack document/prompt hashes. Identity is inferred from source loader and order, not fully hash-established. [Audit, metadata, hashes](../../experiments/historical-replay/results/delphi_pass128_feasibility.json). This count bank is not pooled with the single-attempt binary replay.

The separate [repeated-outcome study](../../experiments/repeated-outcome-replay/report.md) now decomposes task and recorded-attempt sampling exactly from those counts. For 100 sampled tasks, median unassisted attempt-noise share is **92.30%** at one recorded attempt/task; historical prediction reduces total variance only to **0.950×** unassisted, versus **0.320×** when all 128 recorded attempts/task are observed. Sampling every task once leaves median standard error **0.366 percentage points** for the fixed recorded-bank target. Counts are not treated as true success probabilities; fresh attempts have a different variance target. The within-model decomposition does not require cross-model identity, while the prediction comparison retains the inferred-order caveat.

Marin is the Stanford-origin open-development community now associated with Open Athena; it is not an OpenAI project. See the [announcement](https://marin.community/blog/2025/05/19/announcement/).

## 1. Strongest fit: Snowball checkpoint and harness comparisons

[Marin issue 9225](https://github.com/marin-community/marin/issues/9225), by Luke Lee, documents base, SFT, RL, and SFT-then-RL evaluations on SWE-bench Verified random-100 and Terminal-Bench 2. It also covers SFT dose checkpoints, RL updates, summarization, context budgets, and repeated trials. The [launch records](https://gist.github.com/lukedhlee/d152f86a58e8619a988361e1502f9e55) pin Harbor `7b18505a` for the evaluation policy, Terminus-2, Daytona, and serving settings.

This is close to the intended use case: use prior checkpoints' outcomes to evaluate the next checkpoint with fewer task attempts. Preserve protocol-matched slices; the headline RL-from-base row uses one repetition and concurrency 16, whereas other headline rows pool three repetitions at concurrency 32. Some summarization-off probes accidentally changed sampling settings. The issue explicitly says job directories and traces are on JSC Jupiter and offers to attach trials. Those directories were not publicly retrieved here. This is a precise access request, not proof that a full downloadable matrix exists.

The most useful request to Luke is the complete canonical job trees for all comparable checkpoints and all repeats, including failures, task revisions, resolved configs, `result.json`, ATIF trajectories, verifier outputs, timestamps, token usage, and canonical retry selection. Request all attempted tasks rather than representative successful examples. No message has been sent.

## 2. Verified downloadable Harbor bank: 300 trials

[Nemotron Terminal reproduction archive](https://huggingface.co/datasets/laion/sft-repro-thinking-step630-nemotron-terminal-step1888-openthoughts-tblite-2026-08-13), revision `6693bad4ef6ccb447964618827a636f60d6d0df2`.

Downloaded the 85,080,639-byte tar.zst and read archive members without executing files or extracting arbitrary paths. Verified:

- 100 distinct OpenThoughts-TBLite tasks, exactly three attempts each.
- 300 trial `result.json` files and 300 `agent/trajectory.json` files.
- 259 attempts with verifier rewards; 39 full-reward successes; partial rewards also occur.
- 41 unscored infrastructure failures: 39 context-management failures and two other errors.
- 196 agent timeouts remain distinguishable from infrastructure failures.

The release pins Harbor `24e5e67ac93d21c1a2202d6906f6093e0a57b86c`, Terminus-2, temperature 0.6, and 24,576/8,192 input/output token limits. Task source is named `OpenThoughts-TBLite@main`; recover an immutable task revision before a live reproduction.

This is usable immediately for ingestion, repeated-attempt experiments, and trace-based methods. It is only one model endpoint, so it does not by itself supply a rich historical checkpoint axis. Do not silently exclude unscored trials, turn partial rewards into binary labels without specifying the target, or assume a timeout means no verifier result.

## 3. Verified chronological RL bank: eight checkpoints × 100 items

[Mixed RLVR experiment archive](https://huggingface.co/datasets/open-athena/Snowball-67B-A2B-Mixed-RLVR-Experiment-Artifacts), revision `0ed714e5afbe11c13dfb227d6b13ac911a27d253`.

The public file inventory has 19,081 files, including 19 nonaggregate JSONL evaluation exports across historical v104/v111/v112 runs and many compressed trace records. Counts describe this revision and file names, not independent experiments.

Downloaded the v104 evaluations at optimizer steps 0, 2, 4, 6, 8, 10, 12, and 14. Each has 100 rows and the same 100 unique task UUIDs, recoverable from `env_extras.extra_info.nemotron_ultra.uuid`. Records retain prompts, responses, stop reasons, exceptions, domain/provenance, and token reward arrays. Step 14 contains five HTTP errors. Matching by rendered prompt is inferior: failure placeholders and prompt variation reduce apparent overlap even though the UUIDs match.

Crucially, these items declare the `skyrl_gym` route, and the resolved launcher uses `skyrl_train.entrypoints.main_base`. This is a genuine repeated post-training evaluation sequence, but it is not a Harbor ATIF agent benchmark. Reward arrays are token-aligned rewards, not repeated independent answers; some total rewards exceed one. Recover the domain-specific normalization and correctness definition before building a score matrix. This is a good chronological robustness case, including model degradation and infrastructure errors, after that normalization audit.

## 4. Verified conventional evaluation bank: Delphi Stage-E RL

[Stage-E raw Evalchemy artifacts](https://huggingface.co/datasets/laion/delphi-1e23-25b-stageE-rl-eval-artifacts), revision `4aa209d9f86fd653ce8bc03fa5b1047c02f88bd3`.

Five models: one SFT baseline and four RL arms. Downloaded all ten sample JSONLs. Each MATH500 file has 500 distinct document hashes and responses/targets, but no explicit correctness field in the inspected schema; regrading must use the correct historical grader. Each GSM8K file has 2,638 rows representing 1,319 distinct questions under two grading filters. The strict and flexible records reuse completions; they are not two stochastic attempts.

Built a 1,319-question × five-model matrix for the `flexible-extract` exact-match metric, joining on document hashes. This is the most immediately usable complete accuracy matrix from this audit. It supports a small FAQ-style cross-model pilot, but the five arms are not a chronological pretraining sequence. The MATH500 RL arm also makes MATH500 unsuitable as an untouched generalization test.

The separate [Qwen3 baseline pass@k archive](https://huggingface.co/datasets/penfever/delphi-6279-qwen3-base-passatk-evals) was downloaded and inspected. It includes 500 MATH500 items for four model sizes, 1,319 GSM8K items for three sizes, and 30 AIME24 items for four sizes, with `n=128`, success counts, and extracted answers. These are Marin experiment baselines, not Marin-trained checkpoints. Stable item mapping and grading semantics need checking; the schema does not include full agent traces.

The larger [Delphi scaling/RL archive](https://huggingface.co/datasets/penfever/delphi-rl-scaling-laws-6279-evals) has a **231,345,997-byte** tar.gz already downloaded in the ignored cache, revision `39739677eab9c8532bd9e91338b24e9e37d4e03d`. The dated correction above supersedes the original preliminary inventory; the 11 October audit verifies 17 complete protocol-compatible GSM8K columns and retains the item-identity caveat.

## 5. Snowball 2T/5.7T SFT comparison and broad benchmark history

[Issue 8225](https://github.com/marin-community/marin/issues/8225) and its [public archive](https://huggingface.co/datasets/penfever/snowball-5.7t-sft-eval-artifacts), revision `a24bbff70bdbcfeeec5e1fb57fe12656b2bfb4f3`, document two pretraining endpoints, each with Base → Chat → Thinking → Nemotron-Terminal stages. The downloaded source-selection manifests cover 17 conventional benchmarks per endpoint, including MMLU, GSM8K, MATH500, and AIME24: eight stage checkpoints overall. This is not dense monitoring throughout pretraining.

The archive has 5,583 files and raw sample Parquets for selected benchmark/model combinations. A downloaded compact table has 12,174 rows with task, document ID, output, target, grading, and correctness fields. The publicly copied sample tables do not establish full item-level coverage for all 136 benchmark/checkpoint cells, and some samples predate protocol harmonization. Follow the selected-run manifests rather than pooling all archived attempts.

Important audit finding: the archive's 289 top-level ATIF trajectory files belong to a retained historical control job whose record says `infra_failed`; they are not automatically the later successful canonical agentic cohort. The issue publishes later agentic summary scores and the separate 2T archive above, but successful summary scores do not prove every corresponding trace is mirrored here. Some historical harness implementation commits were not retained.

[Snowball post-SFT eval bundle](https://huggingface.co/datasets/marin-community/grug-67b-a2b-snowball-post-sft-evals), tied to [issue 7505](https://github.com/marin-community/marin/issues/7505), provides a broader conventional benchmark/baseline pool. The card advertises 287 score files and 240 sample files; the current API inventory includes additional normalized and resume artifacts, so counts should not be conflated. File-level metadata confirms many baseline model directories, sample JSONLs, and Parquets. This was not fully downloaded or normalized.

## 6. Smaller public agent banks and their limitations

| Release | Verified or documented contents | Assessment |
|---|---|---|
| [Marin-8B TB2](https://huggingface.co/datasets/AlienKevin/marin-8b-tb2-eval-traces) | Downloaded both Parquets: 89 tasks per model, 178 parseable ATIF records, 0 and 1 solves. Harbor/Terminus-2. | Excellent importer smoke test; too little success variation and too few models for the flagship efficiency claim. The split called `base` actually uses Marin-8B-Instruct. |
| [SWE-ZERO traces](https://huggingface.co/datasets/AlienKevin/SWE-ZERO-eval-traces) | Ten JSONL splits, four model conditions, repeated SFT runs, mini-SWE-agent. Download contains 1,034 rows, duplicate/missing tasks in five splits, and only 76 tasks common to every split. | Needs canonical retry selection and reconciliation with published scores. Do not describe as a clean 1,000-trial matrix or assume ATIF/Harbor compatibility. |
| [Repaired Grug traces](https://huggingface.co/datasets/laion/grug-agentic-s3-step1903-repaired-eval-traces) | Card describes 587 exported final episodes from an unfinished three-suite snapshot; 506 scored attempts and very low success. | Incomplete diagnostic snapshot, not a complete evaluation bank; full corpus not downloaded. |
| [Grug agentic v2](https://huggingface.co/datasets/laion/grug-agentic-eval-v2-traces) | Card reports zero examples. | Dataset name alone is not evidence of usable data. |

Additional discovered names include `laion/grug-agentic-s3-step1903-agentic-evals-traces`, `DCAgent2/20260727-222003-grug-agentic-s3-step1903-grug-opencode-id-f947-traces`, and multiple AlienKevin Qwen3 SWE-ZERO/ECHO evaluation releases. These are leads, not audited coverage claims.

## 7. Pretraining: available models versus available per-item history

[Delphi](https://huggingface.co/collections/marin-community/delphi) exposes 88 base-model repositories across compute scales and seeds. This could support a large historical model axis if their per-item results can be obtained. The downloaded [blog-data](https://huggingface.co/datasets/marin-community/delphi-blog-data) `mmlu-emergence` table has 78 aggregate rows across MMLU, HumanEval, and GSM8K; it includes W&B links and soft metrics, not a per-question outcome matrix.

[GDsuite Delphi results](https://huggingface.co/datasets/WillHeld/gdsuite-delphi-result) advertises full `raw/<model>/<family>/<task>.json` outputs. However, the API at revision `23a255644ac58b6dad75bced0c56f3032c84778b` lists only `.gitattributes`, `README.md`, and `summary.jsonl`. The advertised raw tree was not public in that revision. Ask Will Held for the raw per-item export and original Delphi MMLU/lm-eval sample logs. Some model cards also link an `exp1337_eval_suite.py` path that now returns 404 on main; a historical commit is needed.

[Snowball replay index](https://huggingface.co/datasets/open-athena/snowball-replay-index) documents pretraining data selection and approximate campaign replay. It is training-exposure provenance, not evaluation responses. Likewise, SFT teacher traces and RL training rollouts should not be relabeled as held-out evaluation history.

## 8. Newer RL sweeps and access boundaries

The [six-arm loop/length sweep](https://huggingface.co/datasets/open-athena/snowball-rlvr-loop-length-sweep-2026-09-29) repeatedly evaluates the same 100 prompts before training and every two steps. However, its nine public files are a card, summary CSV, figures, and metadata; raw per-item histories were not found there. The [broad-domain campaign](https://huggingface.co/datasets/open-athena/snowball-broad-domain-rlvr-campaign-2026) explicitly excludes raw evaluation-response ZIPs, while preserving configs and metrics. Both are good maintainer requests, not immediately verified trace banks.

The [current evaluation launcher](https://github.com/marin-community/marin/blob/main/experiments/evaluation/README.md) supports Evalchemy and Harbor, durable records, normalized `samples`, and Harbor trajectory `steps` in FineStore. This is a natural future integration surface. An anonymous request to `evaldash.oa.dev` redirected to Google sign-in; public code does not imply anonymous access to the backing records. Private S3/GCS/Iris paths in issues are locators, not downloadable public URLs.

## Recommended study

1. Use the exported five-model GSM8K matrix for a small retrospective correctness and efficiency pilot. Specify one grading filter. Five model columns are a modest starting point, not enough to assert a well-estimated large factor model.
2. Use the 300-trial Harbor bank to build and verify a lossless task/attempt/trajectory importer, preserve failures, and test the distinction between sampling tasks and sampling stochastic attempts.
3. Obtain Luke's protocol-matched checkpoint series for the flagship Harbor study. Train the historical predictor on earlier checkpoints only; evaluate later checkpoints using randomized task selection and valid residual correction. Measure confidence-interval coverage/width and actual token or compute savings against uniform sampling and simple difficulty/paired-difference baselines.
4. Use the mixed-RLVR sequence as a separate temporal-shift case after validating reward normalization. Keep skyrl_gym and Harbor results labeled separately.

For statistical guarantees, specify whether the target is a fixed stored bank mean, expected success over new stochastic attempts, a checkpoint difference, or performance on new tasks. Those are different estimands. Repeated use of a development holdout does not create an untouched generalization test. Fixed-budget intervals do not automatically authorize stopping when a desired width is reached; sequential monitoring needs an appropriate guarantee. Historical predictions can reduce variance but must not replace current observations without correction. No fixed savings factor is established by finding these data.

## Local deliverables

- `experiments/data-audits/audit_marin_data.py`: reproducible offline audit; Python 3.14 for tar.zst.
- `experiments/data-audits/results/marin_data_audit.json`: counts, missingness, identities, source hashes.
- `experiments/data-audits/results/marin_harbor_300_trials.csv`: task/attempt/reward/error manifest.
- `experiments/data-audits/results/marin_delphi_gsm8k_flexible.csv`: 1,319 × 5 accuracy matrix.
- `experiments/data-audits/results/marin_tb2_audit.json`: validation of both compact TB2 Parquets.
- `research/cache/marin-audit/`: downloaded source records, cards, API metadata, selected raw banks, archives, and download manifests. Cache is excluded from Git.

No training, paid inference, or messaging was performed. The 11 October fixed-bank replay is separate from the original availability audit and does not measure live agent savings. Access verification uses public HTTP and local parsing; licenses and source-specific terms remain those of the releases.
