"""Run one native parallel Harbor job; guard cumulative TB4 model cost.

Executed by systemd on the VM. Results persist on its disk after shutdown.
Only OpenRouter receives the API key; no key is written into job configs/logs.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import urllib.request

BASE = Path('/opt/harbor-luna-repeat')
RESULTS = BASE / 'results'
PRIOR_COST = 2.747994505
LIMIT = 20.0
# Leave headroom for concurrent requests and delayed provider usage reporting.
STOP_AT = 19.70


def usage():
    req = urllib.request.Request('https://openrouter.ai/api/v1/key', headers={
        'Authorization': 'Bearer ' + os.environ['OPENROUTER_API_KEY']})
    with urllib.request.urlopen(req, timeout=15) as response:
        return float(json.load(response)['data']['usage'])


def save(state):
    state['updated_at'] = time.time()
    p = RESULTS / 'monitor.tmp'
    p.write_text(json.dumps(state, indent=2) + '\n')
    p.replace(RESULTS / 'monitor.json')


def stop(p):
    if p.poll() is not None:
        return
    os.killpg(p.pid, signal.SIGINT)
    try:
        p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGTERM)
        try:
            p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()


def main():
    os.environ['OPENAI_API_KEY'] = os.environ['OPENROUTER_API_KEY']
    os.environ['OPENAI_BASE_URL'] = 'https://openrouter.ai/api/v1'
    RESULTS.mkdir(exist_ok=True)
    if (RESULTS / 'monitor.json').exists():
        raise RuntimeError('Existing cloud run; refusing automatic duplicate launch')
    state = dict(status='starting', started_at=time.time(), prior_cost_usd=PRIOR_COST,
                 limit_usd=LIMIT, stop_threshold_usd=STOP_AT)
    save(state)
    try:
        baseline = usage()
    except Exception as e:
        state.update(status='billing_unavailable_stopped', error=type(e).__name__)
        save(state)
        return
    baseline_path = BASE / 'preflight-billing.json'
    if baseline_path.exists():
        baseline = json.loads(baseline_path.read_text())['usage_usd']
    state['baseline_usage_usd'] = baseline
    with (RESULTS / 'console.log').open('w') as log:
        p = subprocess.Popen(['/usr/bin/python3', str(BASE/'run_jobs.py')],
                             cwd=BASE, stdout=log, stderr=subprocess.STDOUT,
                             start_new_session=True)
        state.update(status='running', pid=p.pid)
        failures = 0
        try:
            while True:
                budget = json.loads((BASE/'budget.json').read_text())
                state.update(limit_usd=budget['limit_usd'], stop_threshold_usd=budget['stop_at_usd'])
                cost = 0.0
                for path in RESULTS.glob('jobs/*/*/agent/trajectory.json'):
                    try:
                        d = json.loads(path.read_text())
                        cost += float(d.get('final_metrics', {}).get('total_cost_usd', 0) or 0)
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
                state['total_tb4_cost_usd'] = PRIOR_COST + max(
                    cost, state.get('provider_cloud_cost_usd', 0))
                if p.poll() is not None:
                    state.update(status='completed' if p.returncode == 0 else 'failed',
                                 exit_code=p.returncode)
                    break
                if failures >= 3 or state['total_tb4_cost_usd'] >= state['stop_threshold_usd']:
                    state['status'] = 'billing_unavailable_stopped' if failures >= 3 else 'budget_stopped'
                    stop(p)
                    break
                save(state)
                time.sleep(5)
        finally:
            stop(p)
            state['finished_at'] = time.time()
            save(state)
    # Let final provider accounting settle; preserve both cost measurements.
    time.sleep(20)
    try:
        state['provider_cloud_cost_usd'] = max(0.0, usage() - baseline)
        state['total_tb4_cost_usd'] = PRIOR_COST + max(
            state['harbor_cloud_cost_usd'], state['provider_cloud_cost_usd'])
    except Exception:
        pass
    save(state)


if __name__ == '__main__':
    main()
