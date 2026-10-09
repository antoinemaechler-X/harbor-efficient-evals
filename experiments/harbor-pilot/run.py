"""Run native Harbor jobs sequentially with a separate OpenRouter cost watchdog.

No task, agent, or verifier modifications. Stops when key usage since startup
exceeds $5, including any concurrent use of this key. Reporting latency and an
in-flight request can cause overshoot. Raw provider responses are never logged.
"""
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
    env = os.environ.copy()
    for line in (ROOT / ".env").read_text().splitlines():
        parts = shlex.split(line, comments=True)
        if parts and "=" in parts[-1]:
            key, value = parts[-1].split("=", 1)
            if key == "OPENROUTER_API_KEY":
                env[key] = value
    key = env["OPENROUTER_API_KEY"]
    baseline = usage(key)
    state = {"baseline_usage_usd": baseline, "spend_usd": 0, "target_usd": 2,
             "stop_threshold_usd": 5, "started_at": time.time(), "completed": []}
    RESULTS.mkdir(parents=True, exist_ok=True)

    def save():
        state["updated_at"] = time.time()
        temp = RESULTS / "monitor.tmp"
        temp.write_text(json.dumps(state, indent=2) + "\n")
        temp.replace(RESULTS / "monitor.json")

    save()
    for task in ("fix-git", "nginx-request-logging"):
        state["spend_usd"] = usage(key) - baseline
        if state["spend_usd"] > 5:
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
                        state["spend_usd"] = usage(key) - baseline
                        failures = 0
                        state.pop("usage_error", None)
                    except Exception as error:
                        failures += 1
                        state["usage_error"] = type(error).__name__
                    if state["spend_usd"] > 5 or failures >= 3:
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
    state["spend_usd"] = usage(key) - baseline
    state["status"] = "completed"
    save()
    print(json.dumps(state))


if __name__ == "__main__":
    main()
