# Frozen selection prototype

**Completed offline on 11 October 2026.** Question: can FAQ's historical
prediction correction be expressed as an immutable pre-dispatch Harbor plan,
while preserving task/protocol identity, duplicate semantics, and missingness?
This is a dependency-free contract prototype, not an installed Harbor feature.

- [selection.py](selection.py): `plan`, `dispatch`, `observe`, and `report` CLI.
- [test_selection.py](test_selection.py): 16 tests, including exact enumeration
  of all binary three-unit banks and two-draw sequences through the estimator.
- [harbor_adapter.py](harbor_adapter.py): pinned Harbor `JobPlan`/`JobLock` and
  `TrialResult` JSON adapter, with [six more tests](test_harbor_adapter.py).
  [Adapter contract and public-schema fixture](ADAPTER.md).
- [validate_runtime.py](validate_runtime.py): actual pinned-source Pydantic and
  `JobPlan.from_resolved` checks using existing local dependencies;
  [saved validation](results/actual-runtime-2026-10-11/validation.json).
- [fixtures/manifest.json](fixtures/manifest.json): six synthetic tasks with
  separately stored [target outcomes](fixtures/target-outcomes.json). These
  are handwritten fixtures, not a trained predictor or a benchmark result.
- [Completed report](results/synthetic-demo-2026-10-11/report-v2.json),
  [interrupted report](results/synthetic-demo-2026-10-11/report-interrupted-v2.json),
  and [immutable plan](results/synthetic-demo-2026-10-11/plan.json).
- [Design, statistical contract, and proposed Harbor seam](../../research/notes/harbor-integration.md#selection-prototype-11-october-2026).

From the repository root, Python 3.11+; no extra packages, model calls, or Docker:

```bash
python3 -m unittest discover -s experiments/harbor-selection-prototype -p 'test_*.py'
python3 experiments/harbor-selection-prototype/demo.py /tmp/harbor-selection-demo-new
```

The output directory must be new. Every artifact write uses exclusive creation.
The saved `*-v2.json` reports add census and combined-interval fields; the first
reports are retained as development evidence, with the same frozen plan.

Individual commands (choose new output paths):

```bash
python3 experiments/harbor-selection-prototype/selection.py plan \
  experiments/harbor-selection-prototype/fixtures/manifest.json \
  /tmp/selection-plan.json --budget 12 --seed 20261011 --batch-size 2
python3 experiments/harbor-selection-prototype/selection.py dispatch \
  /tmp/selection-plan.json /tmp/selection-dispatch.json
python3 experiments/harbor-selection-prototype/selection.py observe \
  /tmp/selection-plan.json /path/to/normalized-observation.json /tmp/selection-observations
python3 experiments/harbor-selection-prototype/selection.py report \
  /tmp/selection-plan.json /tmp/selection-observations /tmp/selection-report.json
```

`observe` expects one normalized record with `plan_id`, `unit_id`,
`task_digest`, `protocol_sha256`, `status`, `reward`, `cost`, and
`source_sha256`; see the saved observations. Hashes check record consistency,
not the truth of declared provenance. The [pinned adapter](ADAPTER.md) binds a
resolved export to result/lock pairs; actual pinned-source schema/planner checks
now pass. The native export is correctly rejected because its installed-package
metadata lacks the source commit; see the [runtime follow-up](ADAPTER.md#actual-runtime-follow-up).
Live execution remains unverified.

The fixture uses seed **20261011**, twelve with-replacement draws, a 20%
uniform proposal mixture, and dispatch groups of two unique units. All six
units happen to be selected: six cached duplicate draws, **no task savings**.
The unbiased correction is 0.6492, while the fully observed bank mean is
exactly 0.5. The robust Hoeffding interval alone is [0, 1]; intersecting it
with the deterministic observed-bank bounds gives [0.5, 0.5]. This deliberately
exposes redundant with-replacement sampling at small bank size. Use the census
mean when available; the correction is retained to audit the estimator.
When all labels are available, the combined interval is always the exact census
singleton, including on a rare tail realization of the standalone Hoeffding bound.

Only the frozen FAQ correction and simple proposal baselines are implemented.
FAQ's latent factor fitting, posterior updates, active information score,
cross-PPI, PPI++, adaptive batching, and fresh stochastic reruns remain separate
work. There is no optional stopping claim. Any missing/errored selected outcome
suppresses the corrected estimate and its statistical interval; a deterministic
partial-identification interval remains available. Costs are synthetic units
and prior-cost projections, not measured evaluation savings.
