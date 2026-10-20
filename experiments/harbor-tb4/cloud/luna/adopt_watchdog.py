"""Supervise the existing Harbor PID without launching or repeating trials."""
import json
import os
from pathlib import Path
import signal
import time

from run_cloud import RESULTS, PRIOR_COST, usage, save


def alive(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().split(') ', 1)[1][0] != 'Z'
    except FileNotFoundError:
        return False


def terminate_job(pid):
    for sig, wait in [(signal.SIGINT, 30), (signal.SIGTERM, 15), (signal.SIGKILL, 5)]:
        if not alive(pid):
            return
        os.killpg(pid, sig)
        deadline = time.monotonic() + wait
        while alive(pid) and time.monotonic() < deadline:
            time.sleep(1)


def main():
    state = json.loads((RESULTS / 'monitor.json').read_text())
    pid = state['pid']
    baseline = state['baseline_usage_usd']
    state.update(limit_usd=20.0, stop_threshold_usd=19.70, watchdog='adopted-existing-pid')
    failures = 0
    while True:
        # Read settings every iteration so future budget adjustments need no restart.
        budget = json.loads((RESULTS.parent / 'budget.json').read_text())
        state.update(limit_usd=budget['limit_usd'], stop_threshold_usd=budget['stop_at_usd'])
        cost = 0.0
        for p in RESULTS.glob('jobs/*/*/agent/trajectory.json'):
            try:
                cost += float(json.loads(p.read_text()).get('final_metrics', {}).get('total_cost_usd', 0) or 0)
            except (OSError, ValueError):
                pass
        state['harbor_cloud_cost_usd'] = cost
        try:
            state['provider_cloud_cost_usd'] = max(0.0, usage() - baseline)
            failures = 0
            state.pop('billing_error', None)
        except Exception as e:
            failures += 1
            state['billing_error'] = type(e).__name__
        state['total_tb4_cost_usd'] = PRIOR_COST + max(cost, state.get('provider_cloud_cost_usd', 0))
        if not alive(pid):
            job = json.loads((RESULTS / 'jobs/luna-codex-tb4-cloud/result.json').read_text())
            state['status'] = 'completed' if job.get('finished_at') else 'failed'
            break
        if failures >= 3 or state['total_tb4_cost_usd'] >= state['stop_threshold_usd']:
            state['status'] = 'billing_unavailable_stopped' if failures >= 3 else 'budget_stopped'
            terminate_job(pid)
            break
        save(state)
        time.sleep(5)
    state['finished_at'] = time.time()
    save(state)
    time.sleep(20)
    try:
        state['provider_cloud_cost_usd'] = max(0.0, usage() - baseline)
        state['total_tb4_cost_usd'] = PRIOR_COST + max(state['harbor_cloud_cost_usd'], state['provider_cloud_cost_usd'])
    except Exception:
        pass
    save(state)


if __name__ == '__main__':
    main()
