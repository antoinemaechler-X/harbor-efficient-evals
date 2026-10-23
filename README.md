# Efficient agent evaluation

Stanford CS329Z project: use historical task outcomes to evaluate agents with
fewer runs, starting with FAQ and a concrete Harbor integration.

**Collaborator handoff, 19 October 2026.** Completed experiments below are saved
October 9–12 evidence, not live job status. Adaptive FAQ works in offline replay;
the Harbor prototype implements frozen correction. Adaptive execution, measured
live savings, and an upstream Harbor PR remain unfinished.

- **[Experiments](experiments/README.md):** what each experiment tests, its results, and where the code and traces live.
- **[Research](research/README.md):** current state, working notes, papers, and source provenance.
- **[Agent instructions](AGENTS.md):** how to work here and keep the context useful.

## Start here

1. Read [research status](research/STATUS.md) and the
   [experiment index](experiments/README.md) for findings and limitations.
2. Inspect [full-SWE replay](experiments/swe-full-replay/README.md) and its
   [nine-page report](output/pdf/batch-faq-agentic-evaluation-report.pdf): the
   main FAQ, batching, and initialization experiments.
3. Compare the [simple historical/PPI baselines](experiments/swe-ppi-comparison/README.md).
4. For implementation work, start with the
   [Harbor prototype](experiments/harbor-selection-prototype/README.md) and
   [integration design](research/notes/harbor-integration.md).
5. For new experiments, see the [audited DeepSWE bank](experiments/deepswe-public-replay/README.md)
   and [data-access leads](research/notes/evaluation-data-sources.md).

## Offline quick start

Use Python 3.11+ (the main NumPy studies were originally tested on Python 3.12.14).
From the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r experiments/statistical-audits/requirements.txt
python -m unittest discover -s experiments/statistical-audits -p 'test_*.py'
python -m unittest discover -s experiments/harbor-selection-prototype -p 'test_*.py'
python -m unittest discover -s experiments/swe-full-replay -p 'test_*.py'
python -m unittest discover -s experiments/swe-ppi-comparison -p 'test_*.py'
python -m unittest discover -s base-benchmark -p 'test_*.py'
```

These tests use local fixtures and do not launch agents or cloud jobs. The
Harbor prototype tests need only the Python standard library. Other experiment
READMEs document their own tests, dependencies, source retrieval, and commands.
The 19 October handoff passed **87 tests across nine suites** from a clean copy
without ignored caches or vendor checkouts, using Python 3.11.12 and NumPy 2.3.5.
Some data-extraction commands require ignored source caches; the normalized
outcome CSVs and compact completed replay results are included here. Read saved
results first, and use a new output directory when replaying an experiment.

## Code map

| Area | Entry point |
|---|---|
| Adaptive FAQ factor model, sampling and batched updates | [batched_faq.py](experiments/batched-faq-replay/batched_faq.py) |
| Main agentic evaluation and batch-ten study | [full-SWE suite](experiments/swe-full-replay/README.md) |
| Frozen correction, exact intervals and shift checks | [historical replay](experiments/historical-replay/README.md) |
| PPI-style estimator comparisons | [PPI comparison](experiments/swe-ppi-comparison/README.md) |
| Attempt noise and small-bank/statistical checks | [repeated outcomes](experiments/repeated-outcome-replay/README.md), [small banks](experiments/small-bank-planning/README.md), [math audit](experiments/faq-math-audit/README.md) |
| Harbor plan/dispatch/observe/report and JSON adapter | [selection prototype](experiments/harbor-selection-prototype/README.md) |
| Completed real-agent pilots and cloud runners | [TB2](experiments/harbor-pilot/README.md), [TB4](experiments/harbor-tb4/README.md), [corrected Luna](experiments/harbor-tb4/cloud/luna-repeat/README.md) |

Harbor pilot launchers execute paid work; historical budgets and commands are
not authorization to rerun them. No live efficiency comparison has been completed.

Raw traces, downloaded sources, and local dependencies stay outside Git.
Experiment configs, compact results, and research notes belong in Git.
Credentials go in `.env` (see `.env.example`).

The dated TB4 audit retains compact findings and provenance. Its downloaded
web pages, task archives, copied runtime source, and raw sessions remain local;
references to those files are evidence locators, not files supplied by a clone.
Portable links to included evidence work from GitHub. Historical paths inside
JSON manifests are preserved verbatim for provenance.
