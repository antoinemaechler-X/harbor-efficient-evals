# Pinned Harbor JSON adapter

Implemented offline on **11 October 2026**, with **six adapter tests** in
addition to the sixteen selection/statistics tests. It reads the public model
shapes at Harbor commit `17d91f43ffad95d265ed0e32a35d93bc85083516`. The initial
checks used synthetic JSON; the actual-source runtime follow-up is below.

The [fixture](fixtures/harbor-schema/resolved-export.json) is constructed from
the inspected public field definitions; it is not copied from a private trace.
All paths, task digests, rewards, versions, and costs are synthetic. It uses
minimal fields with public defaults omitted. The subsequent check validated
them with actual Pydantic models and full `model_dump(mode="json")` exports.

The actual proposed integration function signatures are:

```python
manifest_from_resolved_plan(export: dict, predictions: dict) -> dict
observation_from_trial_result(plan: dict, result: dict, trial_lock: dict) -> dict
```

At the pre-dispatch seam, given an **already resolved** Harbor `JobPlan`, export:

```python
export = {
    "job_lock": job_plan.job_lock.model_dump(mode="json"),
    "trial_configs": [t.model_dump(mode="json") for t in job_plan.trial_configs],
    "expected_agent_version": expected_agent_version,
    "reward_key": "reward",
}
check_no_environment_values(export)
write_new(destination, export)
```

Preserve row ordering: `JobPlan.trial_configs[i]` corresponds to
`JobPlan.job_lock.trials[i]`. The adapter requires JobLock schema **3**, TrialLock
schema **2**, the exact Harbor commit, one agent config, explicit expected agent
version/reward key, zero automatic retries, and historical predictions for every
trial name. Attempt identity is the already generated unique trial name.

Source mapping:

| Adapter use | Pinned Harbor source |
|---|---|
| Resolved trial/lock ordering | `src/harbor/job_plan.py`, `JobPlan.from_resolved` and `trial_locks` |
| One lock per config | `src/harbor/models/job/lock.py`, `build_job_lock` |
| Config and lock fields | `src/harbor/models/trial/config.py`, `TrialConfig`; `models/job/lock.py`, `TrialLock` |
| Task content identity | `TrialLock.task.digest`, produced by `Packager.compute_content_hash` |
| Outcomes and model cost | `models/trial/result.py`, `TrialResult.verifier_result` / `agent_result.cost_usd` |
| Agent version actually observed | `TrialResult.agent_info.version` |

**Do not join on `TrialResult.task_checksum`:** the inspected source computes
that deprecated field with `dirhash`; the durable lock digest uses the packager's
content hash. The fixture deliberately gives them different values, and a test
requires successful mapping through the lock digest. Pass both `result.json`
and that trial's `lock.json` to the observation adapter.

Full config and per-trial lock hashes are bound before selection. Changed task
contents, timeouts, model, agent version, config routing, or per-trial lock cause
rejection. This strict policy can reject harmless path relocations, which is
preferable to silently weakening identity in an initial prototype. Unpinned Git
branches and package tags are rejected; local tasks are bound through their
resolved content digest. Hashes are consistency checks, not attestations of an
untrusted executor's behavior.

Lock hashes canonically omit null-valued object fields because Harbor persists
per-trial `lock.json` with `exclude_none=True`, whereas an in-memory model dump
can include nulls. This normalization is tested. Config hashes retain the full
exported shape because `TrialResult.config` is saved with a full model dump.

Only finished, single-step results are accepted. A native exception yields a
missing target outcome (`timeout` when its exception type says timeout,
otherwise `integration_error`), even if a reward is also present. No-exception
results require the declared reward key. Missing cost stays missing; the
reported cost scope is model USD only, never total environment or wall time.
Regrading, simulated users, install-only jobs, multistep tasks, automatic retries,
and fresh stochastic reruns require separate extensions. Literal environment
values and obvious credential fields in exports are rejected, not copied into
artifacts; this is deliberately narrower than Harbor's full configuration space.

Offline commands, with new destinations:

```bash
python3 experiments/harbor-selection-prototype/harbor_adapter.py manifest \
  experiments/harbor-selection-prototype/fixtures/harbor-schema/resolved-export.json \
  experiments/harbor-selection-prototype/fixtures/harbor-schema/predictions.json \
  /tmp/harbor-adapted-manifest.json
python3 experiments/harbor-selection-prototype/selection.py plan \
  /tmp/harbor-adapted-manifest.json /tmp/harbor-adapted-plan.json --budget 8 --seed 1
python3 experiments/harbor-selection-prototype/harbor_adapter.py observation \
  /tmp/harbor-adapted-plan.json \
  experiments/harbor-selection-prototype/fixtures/harbor-schema/trial-0-result.json \
  experiments/harbor-selection-prototype/fixtures/harbor-schema/trial-0-lock.json \
  /tmp/harbor-adapted-observation-0.json
```

Store this normalized record with `selection.py observe`; repeat for each
selected unique unit, then use `selection.py report`. The
[saved adapter report](results/harbor-schema-demo-v2-2026-10-11/report.json) was
produced through the CLI. This implements the JSON mapping layer; a live
executor remains future work. Actual schema/planning checks are recorded below.
The earlier `harbor-schema-demo-2026-10-11` output is retained as development
evidence before the null-field normalization was added; use the v2 example.

## Actual runtime follow-up

The existing Harbor tool environment contains **Python 3.13.5**, **Pydantic
2.14.0**, and the dependencies of installed **Harbor 0.24.0**. No dependency was
missing and none was installed. Prepending the repository's pinned Harbor
source directory imports the actual inspected schemas and planner. The four
primary module paths and hashes are verified against the recorded inspection;
Git HEAD matches the source pin. A direct Git blob check timed out and was not
used as source-verification evidence.

[validate_runtime.py](validate_runtime.py) runs these concrete checks with
Python socket operations blocked and no job/trial/agent/environment instantiated:

| Check | Saved result |
|---|---|
| Actual `JobLock`, `TrialLock`, `TrialConfig`, `TrialResult` Pydantic validation | Passed |
| Full model serialization → adapter → report, on synthetic outcomes | Passed |
| Actual `JobPlan.from_resolved`, with two already-local TOML/instruction fixtures | Passed; genuine packager task digests produced |
| Native expanded per-trial config/lock consistency | Passed |
| Unmodified native export → strict adapter | **Rejected**, as expected from missing source commit |

The rejection exposes a real packaging boundary: `_get_harbor_info()` reads
installed distribution metadata, so source-overriding an existing installation
produces `{version: "0.24.0", git_commit_hash: null, is_editable: false}` even
though the executed source is the pinned checkout whose `pyproject.toml` says
0.23.0. The raw native lock is preserved; it was not relabeled to manufacture a
successful roundtrip. The earlier synthetic fixture's declared pin is distinct
from this actual native metadata result.

Reproduce using the existing interpreter and a new output directory:

```bash
/Users/antoinemaechler/.local/share/uv/tools/harbor/bin/python -B \
  experiments/harbor-selection-prototype/validate_runtime.py \
  /tmp/harbor-runtime-validation-new
```

[Validation/provenance](results/actual-runtime-2026-10-11/validation.json),
[actual native JobPlan export](results/actual-runtime-2026-10-11/native-jobplan-export.json),
and [actual-schema fixture report](results/actual-runtime-2026-10-11/schema-roundtrip-report.json)
are saved separately. The task files and outcomes remain synthetic; this proves
schema/planning compatibility, not executor behavior or live evaluation savings.

For an upstream patch, keep the same boundary: add a pure
`export_selection_plan(job_plan: JobPlan, predictor_manifest: dict) -> dict`
after `JobPlan.from_resolved`, preserve its full native `JobLock`, and emit the
selected exact `TrialConfig` mapping before `TrialQueue.submit_batch`. Test this
in `tests/unit/test_job_plan.py` using temporary local tasks and the actual
`TaskDownloadResult` model, with no `Job.run`, `Trial.run`, or Docker fixture.
Add lock serialization and changed-protocol rejection checks beside
`tests/unit/test_trial_lock.py` and `tests/unit/models/test_job_lock.py`.

Resolve the provenance policy before accepting live exports: use a genuinely
installed pinned source build, or explicitly record both loaded-source identity
and distribution identity in the selection sidecar. Do not silently replace the
native lock metadata or weaken the strict guard to accept an unverified version
string. This is a small, identifiable remaining integration task, not a missing
statistical theorem or a need for a new scheduler.
