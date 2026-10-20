"""Validate actual pinned Harbor schemas and a local JobPlan, without execution.

Run with the existing Harbor tool's Python interpreter (see ADAPTER.md).
Uses its installed dependencies, but imports Harbor modules from vendor/harbor.
Does not install packages or instantiate a Job, Trial, agent, or environment.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import sys
import tomllib
from uuid import UUID

from selection import digest, make_plan, read_json, report, write_new
from harbor_adapter import (
    HARBOR_COMMIT,
    manifest_from_resolved_plan,
    observation_from_trial_result,
    validate_config_lock,
)


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "vendor/harbor"


def run(output: Path):
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise FileExistsError("Use a new output directory; validation evidence is not overwritten")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SOURCE / "src"))
    blocked_events = []

    def offline_guard(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.bind", "os.system"}:
            blocked_events.append(event)
            raise RuntimeError(f"Offline validation forbids {event}")
        if event == "subprocess.Popen":
            command = args[1]
            allowed_git = command == ["git", "rev-parse", "HEAD"]
            if not allowed_git:
                blocked_events.append(event)
                raise RuntimeError("Offline validation permits only local Git identity checks")

    sys.addaudithook(offline_guard)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=SOURCE, capture_output=True, text=True, check=True, timeout=5).stdout.strip()
    if commit != HARBOR_COMMIT:
        raise ValueError("Vendor source pin differs from the adapter's supported pin")

    try:
        import harbor.job_plan as job_plan_module
        import harbor.models.job.lock as lock_module
        import harbor.models.trial.config as config_module
        import harbor.models.trial.result as result_module
        from harbor.job_plan import JobPlan
        from harbor.models.job.config import JobConfig
        from harbor.models.job.lock import JobLock, TrialLock
        from harbor.models.trial.config import TaskConfig, TrialConfig
        from harbor.models.trial.result import TrialResult
        from harbor.tasks.client import TaskDownloadResult
    except ImportError as error:
        write_new(output / "validation.json", {
            "status": "unavailable",
            "error_type": type(error).__name__,
            "error": str(error),
            "python": platform.python_version(),
            "source_commit": commit,
            "no_stubs_or_installs": True,
        })
        raise

    loaded_sources = {}
    inspected = read_json(ROOT / "research/sources/harbor-selection-2026-10-11.json")
    inspected_hashes = {entry["path"]: entry["sha256"] for entry in inspected["inspected_files"]}
    for module in (job_plan_module, lock_module, config_module, result_module):
        path = Path(module.__file__).resolve()
        if not path.is_relative_to(SOURCE / "src/harbor"):
            raise RuntimeError("Validation accidentally imported an installed Harbor module")
        relative = str(path.relative_to(ROOT))
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_hash != inspected_hashes[relative]:
            raise RuntimeError("Imported schema/planner differs from the recorded pinned-source inspection")
        loaded_sources[relative] = actual_hash

    fixture = HERE / "fixtures/harbor-schema"
    export = read_json(fixture / "resolved-export.json")
    export["job_lock"] = JobLock.model_validate(export["job_lock"]).model_dump(mode="json")
    export["trial_configs"] = [TrialConfig.model_validate(c).model_dump(mode="json") for c in export["trial_configs"]]
    manifest = manifest_from_resolved_plan(export, read_json(fixture / "predictions.json"))
    plan = make_plan(manifest, budget=8, seed=1)
    observations = []
    for index in range(2):
        result = TrialResult.model_validate(read_json(fixture / f"trial-{index}-result.json")).model_dump(mode="json")
        lock = TrialLock.model_validate(read_json(fixture / f"trial-{index}-lock.json")).model_dump(mode="json", exclude_none=True)
        observations.append(observation_from_trial_result(plan, result, lock))
    schema_report = report(plan, observations)
    if schema_report["census_mean_if_available"] != 0.5 or schema_report["n_completed_units"] != 2:
        raise AssertionError("Actual-schema adapter roundtrip changed the fixture result")
    write_new(output / "schema-expanded-export.json", export)
    write_new(output / "schema-roundtrip-report.json", schema_report)

    tasks = [TaskConfig(path=HERE / f"fixtures/runtime-task-{index}") for index in range(2)]
    config = JobConfig.model_validate({
        "job_name": "offline-plan-only",
        "jobs_dir": str(output / "NEVER-EXECUTED"),
        "n_attempts": 1,
        "n_concurrent_trials": 2,
        "agents": [{"name": "oracle"}],
        "retry": {"max_retries": 0},
        "tasks": [task.model_dump(mode="json") for task in tasks],
    })
    # These records identify already-local fixture files. No TaskClient or
    # downloader is instantiated; no package/dataset/network resolution runs.
    resolved = {task.get_task_id(): TaskDownloadResult(path=task.get_local_path(), download_time_sec=0, cached=True) for task in tasks}
    native = JobPlan.from_resolved(
        config,
        task_configs=tasks,
        metrics={"adhoc": []},
        task_download_results=resolved,
        job_id=UUID("00000000-0000-0000-0000-000000000100"),
    )
    native_export = {
        "job_lock": native.job_lock.model_dump(mode="json"),
        "trial_configs": [trial.model_dump(mode="json") for trial in native.trial_configs],
        "expected_agent_version": "mock-schema-only",
        "reward_key": "reward",
    }
    if len(native.trial_configs) != 2 or len(native.trial_locks) != 2:
        raise AssertionError("Native JobPlan expansion has unexpected multiplicities")
    for trial, lock in zip(native_export["trial_configs"], native_export["job_lock"]["trials"]):
        validate_config_lock(trial, lock)
        if lock["verifier"]["environment_mode"] != "shared":
            raise AssertionError("Native task TOML was not resolved as the expected single-step task")
    native_predictions = {
        "history": {"artifact_sha256": digest({"fixture": "prior-only"}), "predictor": "synthetic-half", "target_labels_excluded": True},
        "by_trial_name": {trial.trial_name: {"prediction": 0.5, "prior_cost": 0.1} for trial in native.trial_configs},
    }
    try:
        manifest_from_resolved_plan(native_export, native_predictions)
        native_adapter = {"status": "accepted", "reason": None}
    except ValueError as error:
        native_adapter = {"status": "rejected", "reason": str(error)}
        if native_export["job_lock"]["harbor"]["git_commit_hash"] == HARBOR_COMMIT:
            raise AssertionError("A source-pinned native plan was unexpectedly rejected") from error
        if "inspected Harbor commit" not in str(error):
            raise
    write_new(output / "native-jobplan-export.json", native_export)
    summary = {
        "date_local": "2026-10-11",
        "python": platform.python_version(),
        "source_commit": commit,
        "source_pyproject_version": tomllib.loads((SOURCE / "pyproject.toml").read_text())["project"]["version"],
        "installed_dependency_runtime": {name: importlib.metadata.version(name) for name in ("harbor", "pydantic", "shortuuid", "dirhash", "pathspec", "platformdirs")},
        "loaded_source_hashes": loaded_sources,
        "source_verification": "Git HEAD equals pin; four actual imported planner/schema files match recorded inspection hashes. Direct local git-show blob check timed out during setup and was not used as evidence.",
        "validator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "checks": {
            "actual_pydantic_models": "passed: JobLock, TrialLock, TrialConfig, TrialResult",
            "expanded_schema_adapter_roundtrip": "passed, on synthetic outcome fixtures",
            "actual_JobPlan_from_resolved": "passed, two already-local task fixtures",
            "native_per_trial_config_lock_consistency": "passed",
            "native_export_adapter": native_adapter,
        },
        "native_harbor_lock_info": native_export["job_lock"]["harbor"],
        "native_task_digests": [lock.task.digest for lock in native.trial_locks],
        "blocked_operations": blocked_events,
        "execution": {"jobs_started": 0, "trials_started": 0, "agents_instantiated": 0, "environments_instantiated": 0, "network_calls": 0, "installs": 0},
        "limitation": "Actual pinned source used installed 0.24.0 dependency/distribution metadata. Unmodified native export lacks the source commit and is correctly rejected by the strict adapter; no lock was rewritten to manufacture compatibility.",
    }
    if blocked_events:
        raise AssertionError("Unexpected attempted network/process activity during schema/planning validation")
    write_new(output / "validation.json", summary)
    print(json.dumps(summary["checks"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output.resolve())
