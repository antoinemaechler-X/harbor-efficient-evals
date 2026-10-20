"""Offline frozen-batch prediction-assisted selection; never launches Harbor.

Standard library only. The supported target is a fixed finite bank of bounded
task-attempt outcomes. This implements FAQ's importance correction with frozen
predictions, not its adaptive factor model or a without-replacement extension.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
from typing import Any


VERSION = "frozen-faq-correction-v1"
STATUSES = {"completed", "integration_error", "timeout", "cancelled", "budget_interrupted"}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text())


def write_new(path: Path, value: Any) -> None:
    """Exclusive create: completed evidence is never overwritten by this CLI."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        stream.write(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def require_hash(value: Any, label: str) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError(f"{label} must be a lowercase SHA-256 hex digest")


def bounded_number(value: Any, low: float, high: float, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"{label} must be finite numeric")
    if not low <= value <= high:
        raise ValueError(f"{label} must be in [{low}, {high}]")


def validate_manifest(manifest: dict) -> None:
    allowed = {"schema_version", "target", "protocol", "history", "units", "cost_unit"}
    if set(manifest) != allowed or manifest["schema_version"] != 1:
        raise ValueError("manifest fields/schema do not match v1")
    if manifest["target"] != "fixed_task_attempt_bank_mean":
        raise ValueError("only a fixed task-attempt bank is supported; fresh reruns require a different contract")
    if not isinstance(manifest["protocol"], dict) or not manifest["protocol"]:
        raise ValueError("protocol must explicitly describe the evaluation conditions")
    if not isinstance(manifest["cost_unit"], str) or not manifest["cost_unit"]:
        raise ValueError("cost_unit is required, even when costs are unknown")
    history = manifest["history"]
    if set(history) != {"artifact_sha256", "predictor", "target_labels_excluded"}:
        raise ValueError("history needs artifact hash, predictor version, and exclusion declaration")
    require_hash(history["artifact_sha256"], "historical artifact")
    if history["target_labels_excluded"] is not True or not history["predictor"]:
        raise ValueError("predictions must be trained independently of this target bank's outcomes")
    units = manifest["units"]
    if not isinstance(units, list) or not units:
        raise ValueError("units must be a nonempty list")
    unit_ids, identities = set(), set()
    for unit in units:
        if set(unit) != {"unit_id", "task_digest", "attempt_id", "prediction", "prior_cost", "harbor_task"}:
            raise ValueError("unit fields must exclude target labels and match v1")
        for key in ("unit_id", "attempt_id"):
            if not isinstance(unit[key], str) or not unit[key]:
                raise ValueError(f"{key} must be a nonempty string")
        require_hash(unit["task_digest"], "task_digest")
        identity = (unit["task_digest"], unit["attempt_id"])
        if unit["unit_id"] in unit_ids or identity in identities:
            raise ValueError("duplicate unit/task-attempt identity in target bank")
        unit_ids.add(unit["unit_id"])
        identities.add(identity)
        bounded_number(unit["prediction"], 0, 1, "prediction")
        if unit["prior_cost"] is not None:
            bounded_number(unit["prior_cost"], 1e-12, 1e100, "prior_cost")
        if not isinstance(unit["harbor_task"], dict):
            raise ValueError("harbor_task must be a resolved task-config record (not executed here)")


def proposal(manifest: dict, policy: str, uniform_mix: float) -> list[float]:
    validate_manifest(manifest)
    bounded_number(uniform_mix, 1e-12, 1, "uniform_mix")
    units = manifest["units"]
    if policy not in {"uniform", "uncertainty", "cost_heuristic"}:
        raise ValueError("unknown proposal policy")
    scores = []
    for unit in units:
        p = unit["prediction"]
        score = 1.0 if policy == "uniform" else math.sqrt(p * (1 - p))
        if policy == "cost_heuristic":
            if unit["prior_cost"] is None:
                raise ValueError("cost_heuristic requires every prior_cost")
            score /= math.sqrt(unit["prior_cost"])
        scores.append(score)
    total = math.fsum(scores)
    n = len(units)
    if total == 0:
        return [1 / n] * n
    q = [(1 - uniform_mix) * score / total + uniform_mix / n for score in scores]
    # Normalize floating point roundoff; the logged q is what sampling uses.
    norm = math.fsum(q)
    return [x / norm for x in q]


def make_plan(manifest: dict, *, budget: int, seed: int, policy: str = "uncertainty", uniform_mix: float = 0.2, batch_size: int = 8, alpha: float = 0.05) -> dict:
    if type(budget) is not int or budget < 1 or type(batch_size) is not int or batch_size < 1:
        raise ValueError("budget and batch_size must be positive integers")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    bounded_number(alpha, 1e-12, 1 - 1e-12, "alpha")
    q = proposal(manifest, policy, uniform_mix)
    units = manifest["units"]
    mean_p = statistics.fmean(unit["prediction"] for unit in units)
    cumulative, total = [], 0.0
    for probability in q:
        total += probability
        cumulative.append(total)
    cumulative[-1] = 1.0
    rng = random.Random(seed)
    draws = []
    selected = []
    seen = set()
    for draw_index in range(budget):
        u = rng.random()
        index = bisect.bisect_right(cumulative, u)
        unit = units[index]
        if index not in seen:
            selected.append(index)
            seen.add(index)
        draws.append({"draw_index": draw_index, "unit_id": unit["unit_id"], "q": q[index], "prediction": unit["prediction"], "mean_prediction": mean_p, "uniform_draw": u})
    body = {
        "schema_version": 1,
        "algorithm": VERSION,
        "manifest": json.loads(canonical(manifest)),
        "manifest_sha256": digest(manifest),
        "protocol_sha256": digest(manifest["protocol"]),
        "predictor_sha256": digest({"history": manifest["history"], "predictions": [unit["prediction"] for unit in units]}),
        "selection": {"budget_draws": budget, "seed": seed, "policy": policy, "uniform_mix": uniform_mix, "batch_size": batch_size, "alpha": alpha, "rng": "python.random.Random/MT19937/random-v1", "semantics": "iid_with_replacement_cached_fixed_labels"},
        "q": q,
        "draws": draws,
        # Batches group dispatch work only; no observations change this plan.
        "dispatch_batches": [[units[i]["unit_id"] for i in selected[start:start + batch_size]] for start in range(0, len(selected), batch_size)],
    }
    return {**body, "plan_id": digest(body)}


def validate_plan(plan: dict) -> None:
    body = {key: value for key, value in plan.items() if key != "plan_id"}
    if digest(body) != plan.get("plan_id"):
        raise ValueError("plan hash mismatch: selection/protocol/predictions were modified")
    selection = plan["selection"]
    rebuilt = make_plan(plan["manifest"], budget=selection["budget_draws"], seed=selection["seed"], policy=selection["policy"], uniform_mix=selection["uniform_mix"], batch_size=selection["batch_size"], alpha=selection["alpha"])
    if rebuilt != plan:
        raise ValueError("plan cannot be reproduced with its declared algorithm and seed")


def dispatch_manifest(plan: dict) -> dict:
    validate_plan(plan)
    units = {unit["unit_id"]: unit for unit in plan["manifest"]["units"]}
    return {
        "plan_id": plan["plan_id"],
        "protocol_sha256": plan["protocol_sha256"],
        "launchable_harbor_job": False,
        "note": "Offline adapter contract. A future executor must bind each unit to a resolved Harbor TrialLock; this file does not launch or authorize work.",
        "batches": [[{"unit_id": uid, "task_digest": units[uid]["task_digest"], "attempt_id": units[uid]["attempt_id"], "harbor_task": units[uid]["harbor_task"], "draw_indices": [draw["draw_index"] for draw in plan["draws"] if draw["unit_id"] == uid]} for uid in batch] for batch in plan["dispatch_batches"]],
    }


def validate_observation(plan: dict, observation: dict) -> None:
    allowed = {"plan_id", "unit_id", "task_digest", "protocol_sha256", "status", "reward", "cost", "source_sha256"}
    if set(observation) != allowed:
        raise ValueError("observation fields must match v1")
    if observation["plan_id"] != plan["plan_id"] or observation["protocol_sha256"] != plan["protocol_sha256"]:
        raise ValueError("observation belongs to a different plan/protocol")
    units = {unit["unit_id"]: unit for unit in plan["manifest"]["units"]}
    uid = observation["unit_id"]
    selected = {draw["unit_id"] for draw in plan["draws"]}
    if uid not in selected or observation["task_digest"] != units[uid]["task_digest"]:
        raise ValueError("observation is unselected or has a different task revision")
    require_hash(observation["source_sha256"], "observation source")
    status = observation["status"]
    if status not in STATUSES:
        raise ValueError("unknown outcome status")
    if status == "completed":
        bounded_number(observation["reward"], 0, 1, "reward")
    elif observation["reward"] is not None:
        raise ValueError("errors/timeouts are missing target outcomes, not graded zeros")
    if observation["cost"] is not None:
        bounded_number(observation["cost"], 0, 1e100, "cost")


def report(plan: dict, observations: list[dict]) -> dict:
    validate_plan(plan)
    by_unit = {}
    for observation in observations:
        validate_observation(plan, observation)
        uid = observation["unit_id"]
        if uid in by_unit:
            raise ValueError("duplicate observation: retries cannot silently replace/count the same unit")
        by_unit[uid] = observation
    units = plan["manifest"]["units"]
    n, budget = len(units), len(plan["draws"])
    selected = {draw["unit_id"] for draw in plan["draws"]}
    completed = {uid: obs for uid, obs in by_unit.items() if obs["status"] == "completed"}
    unresolved = sorted(selected - set(completed))
    prior_costs = [unit["prior_cost"] for unit in units]
    inclusion = [-math.expm1(budget * math.log1p(-q)) if q < 1 else 1.0 for q in plan["q"]]
    known_cost = math.fsum(obs["cost"] for obs in observations if obs["cost"] is not None)
    observed_sum = math.fsum(obs["reward"] for obs in completed.values())
    output = {
        "plan_id": plan["plan_id"],
        "target": plan["manifest"]["target"],
        "n_bank_units": n,
        "n_draws": budget,
        "n_unique_selected": len(selected),
        "n_completed_units": len(completed),
        "n_cached_duplicate_draws": budget - len(selected),
        "status_counts": {status: sum(obs["status"] == status for obs in observations) for status in sorted(STATUSES)},
        "unresolved_units": unresolved,
        "status": "incomplete" if unresolved else "complete",
        "estimate": None,
        "hoeffding_interval": None,
        "iid_draw_standard_error_diagnostic": None,
        "census_mean_if_available": observed_sum / n if len(completed) == n else None,
        "bank_identification_interval": [observed_sum / n, (observed_sum + n - len(completed)) / n],
        "combined_interval": None,
        "cost": {"unit": plan["manifest"]["cost_unit"], "known_observed_cost": known_cost, "n_observations_missing_cost": sum(obs["cost"] is None for obs in observations), "expected_unique_units": math.fsum(inclusion), "expected_cost_from_prior_unique_cache": None if any(c is None for c in prior_costs) else math.fsum(c * pi for c, pi in zip(prior_costs, inclusion)), "interpretation": "prior-cost projection, not a bill or measured real-world saving"},
        "interval_contract": "Fixed budget and frozen iid proposals; bounded fixed bank labels. Not a confidence sequence; do not stop at a favorable prefix or retain only fast completions.",
    }
    if unresolved:
        return output
    corrections = [(completed[draw["unit_id"]]["reward"] - draw["prediction"]) / (n * draw["q"]) for draw in plan["draws"]]
    estimate = plan["draws"][0]["mean_prediction"] + statistics.fmean(corrections)
    lower = min(-unit["prediction"] / (n * q) for unit, q in zip(units, plan["q"]))
    upper = max((1 - unit["prediction"]) / (n * q) for unit, q in zip(units, plan["q"]))
    alpha = plan["selection"]["alpha"]
    radius = (upper - lower) * math.sqrt(math.log(2 / alpha) / (2 * budget))
    lo, hi = max(0.0, estimate - radius), min(1.0, estimate + radius)
    identified_lo, identified_hi = output["bank_identification_interval"]
    combined_lo, combined_hi = max(lo, identified_lo), min(hi, identified_hi)
    if len(completed) == n:
        # A census identifies the target even on a rare Hoeffding tail event.
        combined_lo = combined_hi = observed_sum / n
    output.update({
        "estimate": estimate,  # Do not clip an unbiased estimator.
        "hoeffding_interval": [lo, hi] if lo <= hi else [],
        "hoeffding_radius_unclipped": radius,
        "confidence_level": 1 - alpha,
        "combined_interval": [combined_lo, combined_hi] if combined_lo <= combined_hi else [],
        "iid_draw_standard_error_diagnostic": math.sqrt(statistics.variance(corrections) / budget) if budget > 1 else None,
    })
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan_parser = sub.add_parser("plan")
    plan_parser.add_argument("manifest", type=Path)
    plan_parser.add_argument("output", type=Path)
    plan_parser.add_argument("--budget", type=int, required=True)
    plan_parser.add_argument("--seed", type=int, required=True)
    plan_parser.add_argument("--policy", choices=["uniform", "uncertainty", "cost_heuristic"], default="uncertainty")
    plan_parser.add_argument("--uniform-mix", type=float, default=0.2)
    plan_parser.add_argument("--batch-size", type=int, default=8)
    plan_parser.add_argument("--alpha", type=float, default=0.05)
    dispatch_parser = sub.add_parser("dispatch")
    dispatch_parser.add_argument("plan", type=Path)
    dispatch_parser.add_argument("output", type=Path)
    observe_parser = sub.add_parser("observe")
    observe_parser.add_argument("plan", type=Path)
    observe_parser.add_argument("observation", type=Path)
    observe_parser.add_argument("directory", type=Path)
    report_parser = sub.add_parser("report")
    report_parser.add_argument("plan", type=Path)
    report_parser.add_argument("directory", type=Path)
    report_parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "plan":
        value = make_plan(read_json(args.manifest), budget=args.budget, seed=args.seed, policy=args.policy, uniform_mix=args.uniform_mix, batch_size=args.batch_size, alpha=args.alpha)
        write_new(args.output, value)
    elif args.command == "dispatch":
        write_new(args.output, dispatch_manifest(read_json(args.plan)))
    elif args.command == "observe":
        plan, observation = read_json(args.plan), read_json(args.observation)
        validate_plan(plan)
        validate_observation(plan, observation)
        filename = hashlib.sha256(observation["unit_id"].encode()).hexdigest() + ".json"
        write_new(args.directory / filename, observation)
    elif args.command == "report":
        if not args.directory.is_dir():
            raise ValueError("observation directory is missing")
        observations = [read_json(path) for path in sorted(args.directory.glob("*.json"))]
        write_new(args.output, report(read_json(args.plan), observations))


if __name__ == "__main__":
    main()
