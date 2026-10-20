# ProgramBench public score audit

**12 October 2026: heatmap extracted; protocol audit incomplete; no replay run.**
The [official task page](https://programbench.com/tasks/) publishes a 25-condition
by 200-task score heatmap. There are **4,980 numeric cells and 20 missing cells**,
not a complete dense matrix. Missing values remain blank. Conditions include
different models and reasoning levels; no Muse Wonder outcome column was found.

[Results](results/2026-10-12/) retain partial test-pass rates and a candidate
binary endpoint `score >= 0.95`, matching the registry's near-resolved definition
and the endpoint named in Wonder's model card. The pinned registry compiler
uses the full 200-task denominator, applies ignored-test filtering and can
preserve selected website entries. Therefore extracting the heatmap does not
independently reproduce every submission's raw tests.

Before replay, audit submission manifests, attempt identity, mini-swe-agent
versions, ignored-test changes, missing-cell causes and model-family grouping.
No timestamps or measured average runtime were verified. The current
[Harbor port](https://hub.harborframework.com/datasets/bencalvert04/programbench)
has 200 tasks and reports `almost_resolved` for the >=95% endpoint; its default
`reward` is a partial score. Port availability is not protocol equivalence to
Meta's run.

`python3 experiments/programbench-public-audit/extract.py` regenerates from the
ignored cached official page and registry source files, refusing an existing
output directory. [Provenance](../../research/sources/programbench-audit-2026-10-12.json)
records source hashes and the remaining checks. Raw test reports (~22 MB per
condition) and trajectories were not downloaded; no inference or paid job ran.
