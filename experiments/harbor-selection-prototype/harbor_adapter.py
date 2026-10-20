"""Strict offline adapter for resolved Harbor JSON at one inspected source pin.

No imports of Harbor, no downloads or launches. Input is an explicit export of
JobPlan.job_lock and JobPlan.trial_configs, not a raw job config that still needs
dataset resolution. Prototype intentionally supports one agent and no retries.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from selection import digest, read_json, require_hash, validate_manifest, validate_observation, validate_plan, write_new


HARBOR_COMMIT = "17d91f43ffad95d265ed0e32a35d93bc85083516"


def omit_null_fields(value):
    """Harbor persists per-trial lock.json with exclude_none=True."""
    if isinstance(value, dict):
        return {key: omit_null_fields(child) for key, child in value.items() if child is not None}
    if isinstance(value, list):
        return [omit_null_fields(child) for child in value]
    return value


def task_digest(lock):
    value = lock["task"]["digest"]
    if not isinstance(value, str) or not value.startswith("sha256:"):
        raise ValueError("TrialLock requires a resolved sha256 task digest")
    value = value.removeprefix("sha256:")
    require_hash(value, "TrialLock task digest")
    return value


def check_no_environment_values(value):
    """Do not copy credentials into a synthetic/reviewable export by accident.

    Deliberately restrictive; a production adapter needs a reviewed redaction
    and identity scheme before supporting env-bearing configs.
    """
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {"env", "environment_variables", "api_key", "token", "password", "secret"} and child:
                raise ValueError("credential/env-bearing configs are unsupported by this offline adapter")
            check_no_environment_values(child)
    elif isinstance(value, list):
        for child in value:
            check_no_environment_values(child)


def validate_config_lock(config, lock):
    if lock.get("schema_version") != 2:
        raise ValueError("Expected pinned Harbor TrialLock schema 2")
    if config.get("source_trial") or config.get("install_only") or config.get("user_agent"):
        raise ValueError("Regrade/install-only/simulated-user trials are not supported")
    for key in ("agent", "environment", "install_only", "timeout_multiplier", "agent_timeout_multiplier", "verifier_timeout_multiplier", "agent_setup_timeout_multiplier", "environment_build_timeout_multiplier"):
        if omit_null_fields(config.get(key)) != omit_null_fields(lock.get(key)):
            raise ValueError(f"TrialConfig/TrialLock mismatch: {key}")
    verifier = {key: value for key, value in lock.get("verifier", {}).items() if key != "environment_mode"}
    if omit_null_fields(config.get("verifier", {})) != omit_null_fields(verifier) or verifier.get("disable"):
        raise ValueError("Verifier mismatch or disabled verifier")
    task, resolved = config["task"], lock["task"]
    if resolved["type"] == "git":
        if any(task.get(key) != resolved.get(key) for key in ("git_url", "git_commit_id", "path")):
            raise ValueError("Git task config must already match the resolved lock")
        commit = task.get("git_commit_id")
        if not isinstance(commit, str) or len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
            raise ValueError("Git task requires an explicit commit, not a branch/tag")
    elif resolved["type"] == "package":
        if task.get("name") != resolved["name"] or task.get("ref") != resolved["digest"]:
            raise ValueError("Package task requires its resolved digest ref")
    elif resolved["type"] == "local":
        if task.get("path") != resolved.get("path"):
            raise ValueError("Local task path differs from resolved lock")
    else:
        raise ValueError("Unsupported Harbor task type")
    task_digest(lock)


def manifest_from_resolved_plan(export, predictions):
    """Map an in-memory JobPlan export + historical predictions to our bank.

    export: {job_lock, trial_configs, expected_agent_version, reward_key}.
    predictions: {history, by_trial_name: {name: {prediction, prior_cost}}}.
    The exporter must preserve trial_configs[i] <-> job_lock.trials[i].
    """
    check_no_environment_values(export)
    job_lock, configs = export["job_lock"], export["trial_configs"]
    if job_lock.get("schema_version") != 3 or job_lock.get("harbor", {}).get("git_commit_hash") != HARBOR_COMMIT:
        raise ValueError("Adapter only supports JobLock schema 3 at the inspected Harbor commit")
    if job_lock.get("retry", {}).get("max_retries") != 0:
        raise ValueError("Retries require a separate attempt-identity design; set max_retries=0")
    if not export.get("expected_agent_version") or not export.get("reward_key"):
        raise ValueError("Expected agent version and explicit reward key are required")
    if not configs or len(configs) != len(job_lock["trials"]):
        raise ValueError("Resolved trial config/lock rows must match one-for-one")
    units, bindings, agent_hashes = [], {}, set()
    for config, lock in zip(configs, job_lock["trials"]):
        validate_config_lock(config, lock)
        name = config.get("trial_name")
        if not isinstance(name, str) or not name or name in bindings:
            raise ValueError("Unique resolved trial names are required")
        prior = predictions["by_trial_name"][name]
        agent = config["agent"]
        agent_hashes.add(digest(agent))
        bindings[name] = {"config_sha256": digest(config), "trial_lock_sha256": digest(omit_null_fields(lock)), "agent_name": agent.get("name"), "model_name": agent.get("model_name")}
        units.append({"unit_id": name, "attempt_id": name, "task_digest": task_digest(lock), "harbor_task": config["task"], "prediction": prior["prediction"], "prior_cost": prior["prior_cost"]})
    if len(agent_hashes) != 1 or set(predictions["by_trial_name"]) != set(bindings):
        raise ValueError("Exactly one agent and predictions for exactly the resolved bank are required")
    manifest = {"schema_version": 1, "target": "fixed_task_attempt_bank_mean", "history": predictions["history"], "cost_unit": "model_cost_usd_only", "units": units,
                "protocol": {"adapter": "pinned-harbor-json-v1", "harbor_commit": HARBOR_COMMIT, "job_lock_sha256": digest(job_lock), "expected_agent_version": export["expected_agent_version"], "reward_key": export["reward_key"], "timeout_policy": "missing_target_outcome", "duplicate_semantics": "cache_one_fixed_outcome_per_resolved_trial", "bindings": bindings}}
    validate_manifest(manifest)
    return manifest


def observation_from_trial_result(plan, result, trial_lock):
    """Validate result.json AND that trial's lock.json, then extract one reward.

    TrialResult.task_checksum is a deprecated dirhash. It is NOT the same
    algorithm as TrialLock.task.digest and must not be used to join the bank.
    """
    validate_plan(plan)
    protocol = plan["manifest"]["protocol"]
    if protocol.get("adapter") != "pinned-harbor-json-v1" or protocol.get("harbor_commit") != HARBOR_COMMIT:
        raise ValueError("Plan was not made by this pinned Harbor adapter")
    name = result.get("trial_name")
    binding = protocol["bindings"].get(name)
    if binding is None or digest(result["config"]) != binding["config_sha256"] or digest(omit_null_fields(trial_lock)) != binding["trial_lock_sha256"]:
        raise ValueError("Result config or per-trial lock differs from the pre-dispatch binding")
    task, task_id = result["config"]["task"], result.get("task_id", {})
    if task.get("name"):
        org, name_part = task["name"].split("/", 1)
        expected_task_id = {"org": org, "name": name_part, "ref": task.get("ref")}
    elif task.get("git_url"):
        expected_task_id = {key: task.get(key) for key in ("git_url", "git_commit_id", "path")}
    else:
        expected_task_id = {"path": task.get("path")}
    if omit_null_fields(task_id) != omit_null_fields(expected_task_id):
        raise ValueError("TrialResult.task_id differs from the bound config")
    agent = result["agent_info"]
    if agent["name"] != binding["agent_name"] or agent["version"] != protocol["expected_agent_version"] or (agent.get("model_info") or {}).get("name") != binding["model_name"]:
        raise ValueError("Observed agent/model/version differs from declared protocol")
    if not result.get("finished_at") or result.get("step_results"):
        raise ValueError("Only finished single-step TrialResults are supported")
    exception = result.get("exception_info")
    if exception:
        status = "timeout" if "timeout" in exception.get("exception_type", "").lower() else "integration_error"
        reward = None
    else:
        rewards = (result.get("verifier_result") or {}).get("rewards") or {}
        if protocol["reward_key"] not in rewards:
            raise ValueError("Finished trial has no declared reward; do not silently coerce to zero")
        status, reward = "completed", rewards[protocol["reward_key"]]
    observation = {"plan_id": plan["plan_id"], "unit_id": name, "task_digest": task_digest(trial_lock), "protocol_sha256": plan["protocol_sha256"], "status": status, "reward": reward, "cost": (result.get("agent_result") or {}).get("cost_usd"), "source_sha256": digest({"result": result, "trial_lock": trial_lock})}
    validate_observation(plan, observation)
    return observation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("manifest")
    prepare.add_argument("export", type=Path)
    prepare.add_argument("predictions", type=Path)
    prepare.add_argument("output", type=Path)
    observe = sub.add_parser("observation")
    observe.add_argument("plan", type=Path)
    observe.add_argument("result", type=Path)
    observe.add_argument("trial_lock", type=Path)
    observe.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "manifest":
        output = manifest_from_resolved_plan(read_json(args.export), read_json(args.predictions))
    else:
        output = observation_from_trial_result(read_json(args.plan), read_json(args.result), read_json(args.trial_lock))
    write_new(args.output, output)


if __name__ == "__main__":
    main()
