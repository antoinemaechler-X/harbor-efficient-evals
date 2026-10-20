"""Create an offline fixture plan and its completed/incomplete reports."""

import argparse
from pathlib import Path

from selection import digest, dispatch_manifest, make_plan, read_json, report, write_new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New output directory; existing artifacts are never replaced")
    args = parser.parse_args()
    root = Path(__file__).parent
    manifest = read_json(root / "fixtures/manifest.json")
    # The planner never receives the target labels.
    plan = make_plan(manifest, budget=12, seed=20261011, batch_size=2)
    write_new(args.output / "plan.json", plan)
    write_new(args.output / "dispatch.json", dispatch_manifest(plan))
    labels = read_json(root / "fixtures/target-outcomes.json")
    selected = {draw["unit_id"] for draw in plan["draws"]}
    observations = []
    for unit in manifest["units"]:
        uid = unit["unit_id"]
        if uid not in selected:
            continue
        row = labels[uid]
        observation = {"plan_id": plan["plan_id"], "unit_id": uid, "task_digest": unit["task_digest"], "protocol_sha256": plan["protocol_sha256"], "status": "completed", "reward": row["reward"], "cost": row["cost"], "source_sha256": digest(row)}
        observations.append(observation)
        write_new(args.output / "observations" / f"{uid}.json", observation)
    write_new(args.output / "report.json", report(plan, observations))
    incomplete = [dict(obs) for obs in observations]
    incomplete[-1].update(status="budget_interrupted", reward=None)
    write_new(args.output / "report-interrupted.json", report(plan, incomplete))
    print(f"Saved synthetic demonstration to {args.output}; no Harbor launches or model calls.")


if __name__ == "__main__":
    main()
