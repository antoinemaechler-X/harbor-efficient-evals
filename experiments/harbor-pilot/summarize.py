"""Summarize native trial results without changing the runs or calling models."""
from datetime import datetime
import json
from pathlib import Path

base = Path(__file__).resolve().parent
batch = json.loads((base / 'batch-10.json').read_text())
rows = []
for task in batch['tasks']:
    for path in sorted((base / 'results/jobs' / ('qwen-' + task)).glob('*/result.json')):
        data = json.loads(path.read_text())
        agent = data.get('agent_result') or {}
        verifier = data.get('verifier_result') or {}
        def duration(start, end):
            return round((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds(), 2) if start and end else None
        timing = data.get('agent_execution') or {}
        row = {
            'task': task,
            'reward': (verifier.get('rewards') or {}).get('reward'),
            'error': (data.get('exception_info') or {}).get('exception_type'),
            'duration_seconds': duration(data.get('started_at'), data.get('finished_at')),
            'agent_seconds': duration(timing.get('started_at'), timing.get('finished_at')),
            'agent_turns': (agent.get('metadata') or {}).get('n_episodes'),
            'input_tokens': agent.get('n_input_tokens'),
            'cached_input_tokens': agent.get('n_cache_tokens'),
            'output_tokens': agent.get('n_output_tokens'),
            'cost_usd': agent.get('cost_usd'),
            'trial_path': str(path.parent.relative_to(base)),
        }
        ctrf = path.parent / 'verifier/ctrf.json'
        if ctrf.exists():
            tests = json.loads(ctrf.read_text()).get('results', {})
            row['test_summary'] = tests.get('summary')
            row['failed_tests'] = [t['name'] for t in tests.get('tests', []) if t.get('status') == 'failed']
        rows.append(row)
report = {
    'dataset': 'terminal-bench@2.0', 'task_commit': batch['dataset_commit'],
    'model': 'openrouter/qwen/qwen3-coder', 'agent': 'terminus-2',
    'harbor_version': '0.24.0', 'limit_usd': batch['limit_usd'],
    'n_completed': len(rows), 'n_passed': sum(r['reward'] == 1 for r in rows),
    'total_model_cost_usd': sum(r['cost_usd'] or 0 for r in rows),
    'total_trial_seconds': sum(r['duration_seconds'] or 0 for r in rows),
    'runs': rows,
    'scope': 'Selected exploratory tasks, one attempt each; not a representative Terminal-Bench score.',
}
(base / 'summary-10.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k: v for k, v in report.items() if k != 'runs'}))
for row in rows:
    print(json.dumps({k: row[k] for k in ('task', 'reward', 'error', 'duration_seconds', 'agent_turns', 'cost_usd', 'failed_tests') if k in row}))
