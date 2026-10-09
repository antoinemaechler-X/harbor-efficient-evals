"""Run native Harbor jobs sequentially with a separate OpenRouter cost watchdog.

No task, agent, or verifier modifications. Stops when key usage since startup
exceeds the selected limit, including any concurrent use of this key. Reporting latency and an
in-flight request can cause overshoot. Raw provider responses are never logged.
"""
import argparse
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent
RESULTS = BASE / "results"


def usage(key):
    request = urllib.request.Request(
        "https://openrouter.ai/api/v1/key",
        headers={"Authorization": "Bearer " + key, "User-Agent": "harbor-efficient-evals"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.load(response)["data"]
    return float(data["usage"])


def stop(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGINT)
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=float, default=4.0)
    parser.add_argument('--prior-cost', type=float, default=0.0)
    parser.add_argument('tasks', nargs='*', default=['fix-git', 'nginx-request-logging'])
    args = parser.parse_args()
    if args.limit <= 0 or args.prior_cost < 0:
        parser.error('Limit must be positive and prior cost nonnegative.')
    for task in args.tasks:
        if not (BASE / 'configs' / (task + '.json')).is_file():
            parser.error('Missing task config: ' + task)
        if (RESULTS / 'jobs' / ('qwen-' + task)).exists():
            parser.error('Job already exists; refusing to rerun: ' + task)
    env = os.environ.copy()
    for line in (ROOT / ".env").read_text().splitlines():
        parts = shlex.split(line, comments=True)
        if parts and "=" in parts[-1]:
            key, value = parts[-1].split("=", 1)
            if key == "OPENROUTER_API_KEY":
                env[key] = value
    key = env["OPENROUTER_API_KEY"]
    baseline = usage(key) - args.prior_cost
    state = {"baseline_usage_usd": baseline, "spend_usd": args.prior_cost, "target_usd": 2,
             "stop_threshold_usd": args.limit, "started_at": time.time(),
             "tasks": args.tasks, "prior_cost_usd": args.prior_cost, "completed": []}
    RESULTS.mkdir(parents=True, exist_ok=True)

    def save():
        state["updated_at"] = time.time()
        temp = RESULTS / "monitor.tmp"
        temp.write_text(json.dumps(state, indent=2) + "\n")
        temp.replace(RESULTS / "monitor.json")

    def update_spend():
        state['provider_spend_usd'] = usage(key) - baseline
        # Count only this batch plus its explicit prior cost. Trajectory metrics
        # update before the provider's key usage counter and reduce reporting lag.
        total = args.prior_cost
        for task in args.tasks:
            for path in (RESULTS / 'jobs' / ('qwen-' + task)).glob('*/agent/trajectory.json'):
                try:
                    data = json.loads(path.read_text())
                    total += float(data.get('final_metrics', {}).get('total_cost_usd', 0) or 0)
                except (OSError, ValueError):
                    pass  # The agent may be in the middle of writing this file.
        state['harbor_cost_usd'] = total
        state['spend_usd'] = max(state['provider_spend_usd'], total)

    save()
    for task in args.tasks:
        update_spend()
        if state["spend_usd"] > args.limit:
            state["status"] = "budget_stopped"
            save()
            return
        state.update(status="running", task=task)
        save()
        command = ["harbor", "run", "--config", str(BASE / "configs" / (task + ".json"))]
        with (RESULTS / (task + ".log")).open("w") as log:
            process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            state["pid"] = process.pid
            failures = 0
            try:
                while process.poll() is None:
                    try:
                        update_spend()
                        failures = 0
                        state.pop("usage_error", None)
                    except Exception as error:
                        failures += 1
                        state["usage_error"] = type(error).__name__
                    if state["spend_usd"] > args.limit or failures >= 3:
                        state["status"] = "budget_stopped" if failures < 3 else "billing_unavailable_stopped"
                        stop(process)
                        save()
                        return
                    save()
                    time.sleep(5)
            finally:
                stop(process)
        state["completed"].append({"task": task, "exit_code": process.returncode})
        save()
        if process.returncode:
            state["status"] = "failed"
            save()
            return
    update_spend()
    state["status"] = "completed"
    save()
    print(json.dumps(state))


if __name__ == "__main__":
    main()
