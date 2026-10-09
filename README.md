# harbor-efficient-evals

Project workspace for [Stanford CS329Z: Engineering AI Agents](https://cs329z.stanford.edu/). We are exploring efficient agent evaluation with Harbor, starting with small runs to inspect agent traces, measure runtime and model costs, and understand the evaluation workflow.

## Local credentials

Copy `.env.example` to `.env` and fill in the keys locally. The `.env` file is ignored by Git; never put credentials in experiment configs, logs, or commits. Load the keys in the terminal used to launch an experiment:

```bash
chmod 600 .env
set -a
source .env
set +a
```

Credentials are configured locally and authentication has been verified for Tinker and OpenRouter. The first [native Harbor pilot](experiments/harbor-pilot/README.md) evaluates Qwen3 Coder through Terminus-2 on two original Terminal-Bench 2.0 tasks.

## Research background

Research snapshot: **4 October 2026, Pacific time**. This is a persistent research workspace, not an implemented Harbor extension or a completed empirical study.

**Current recommendation:** investigate cost-efficient estimation of an unchanged agent's full-budget score using partial traces, randomized continuation, and honest uncertainty. The core bias-corrected estimator is established statistics; a research contribution must come from the sequential design, useful guarantees, and demonstrated savings under realistic agent workloads.

The user's prior extension with Skyler Wu already covers **sampling without replacement**. Do not pitch that as new work.

## Read first

- [Research brief and project choices](research/notes/research-brief.md)
- [Annotated literature, with reading depth and overlap](research/notes/literature.md)
- [Statistical targets, derivations, and failure modes](research/notes/statistical-design.md)
- [Harbor architecture and contribution plan](research/notes/harbor-integration.md)
- [Data audit, synthetic results, and experiment protocol](research/notes/experiments-and-data.md)
- [Private technical question about FAQ's oracle theorem](research/notes/faq-oracle-check.md)
- [Persistent project context](research/PROJECT_CONTEXT.md)

## Reproduce the local calculations

Python 3.11+ and NumPy are sufficient. No model API, GPU, or Harbor installation is needed for the statistical prototypes. The initial run used Python 3.12.14 with NumPy 2.3.5; the NumPy version is pinned in `experiments/requirements.txt`.

```bash
python3 -m unittest discover -s experiments -p 'test_*.py'
python3 experiments/simulate_audits.py
python3 experiments/faq_oracle_check.py
```

These commands regenerate synthetic results and the exact oracle-policy enumeration. They do **not** establish real-world evaluation savings. Five tests check exact estimator identities, exhaustive small-population interval coverage, and allocation behavior.

Public sources and two small sample trace archives are cached locally. Fetch only missing files, then reproduce the data availability audit:

```bash
python3 research/fetch_sources.py
python3 research/snapshot_sources.py
python3 experiments/audit_public_data.py
```

The download list includes a roughly 75 MB trace manifest. Source URLs are in [downloads.json](research/sources/downloads.json); original download timestamps and hashes are preserved in [cache-inventory.json](research/sources/cache-inventory.json). Mutable URLs can change; a future fresh download is not necessarily the same corpus. Repository URLs and exact inspected commits are in [repositories.json](research/sources/repositories.json). `vendor/` contains the local read-only clones; `research/cache/` contains PDFs, extracted text, HTML, JSON, and sample archives. Both are ignored by Git to keep source history small.

No paid evaluations were run, no cluster was used, and no upstream issue or pull request was posted. The research notes and code were produced with Codex assistance; verify all claims before using them in a submission. CS329Z requires an AI-use disclosure at each project milestone.
