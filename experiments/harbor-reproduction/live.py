"""Run the pinned GPQA physics example once in Docker and report its verifier reward."""
import argparse
import csv
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).with_name("live-task.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    args = parser.parse_args()
    key = os.environ.get("OPENROUTER_API_KEY") or dotenv_values(args.env_file).get("OPENROUTER_API_KEY")
    if not key:
        parser.exit(2, "Set OPENROUTER_API_KEY in .env (see .env.example).\n")
    if not shutil.which("docker") or subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL,
                                                   stderr=subprocess.DEVNULL).returncode:
        parser.exit(2, "Start Docker with the Compose plugin, then run ./reproduce --live.\n")

    config = json.loads(CONFIG.read_text())
    task = Path(config["tasks"][0]["path"]).name
    model = config["agents"][0]["model_name"]
    with (ROOT / "data/harbor-history.csv").open(newline="") as stream:
        reader = csv.DictReader(stream)
        base_models = [name for name in reader.fieldnames[2:] if "@" not in name]
        row = next(r for r in reader if r["benchmark"] == "gpqa-diamond" and r["task"] == task)
        passes = sum(float(row[name]) for name in base_models)
    output = ROOT / "runs"
    output.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="gpqa-", dir=output))
    print(f"GPQA Diamond · task {task} · {model}\nHistorical passes: {passes:g}/{len(base_models)}"
          f"\nRun directory: {run}", flush=True)
    process = subprocess.run(["harbor", "run", "-c", str(CONFIG), "-o", str(run), "--job-name", "live"],
                             env={**os.environ, "OPENROUTER_API_KEY": key})
    results = list((run / "live").glob("*/result.json"))
    if len(results) != 1:
        raise SystemExit(f"Expected one trial record, found {len(results)}. Inspect {run}")
    trial = json.loads(results[0].read_text())
    error = (trial.get("exception_info") or {}).get("exception_type")
    reward = ((trial.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    if error or process.returncode or reward is None:
        raise SystemExit(f"Trial incomplete: exception={error}, reward={reward}, exit={process.returncode}. See {run}")
    cost = (trial.get("agent_result") or {}).get("cost_usd")
    print(f"Task {task} verifier reward: {reward:g}")
    if cost is not None:
        print(f"Harbor-reported model cost: USD {cost:.6f}")


if __name__ == "__main__":
    main()
