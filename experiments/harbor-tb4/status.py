"""Print a compact local snapshot without invoking any model or provider API."""
import json
from pathlib import Path

base = Path(__file__).resolve().parent
monitor = json.loads((base / 'results/monitor.json').read_text())
print(json.dumps(monitor))
for job in sorted((base / 'results/jobs').glob('qwen-*')):
    for trial in job.iterdir():
        if not trial.is_dir():
            continue
        result = trial / 'result.json'
        trajectory = trial / 'agent/trajectory.json'
        row = {'task': job.name.removeprefix('qwen-')}
        if result.exists():
            data = json.loads(result.read_text())
            row.update(reward=data.get('verifier_result'), error=data.get('exception_info'),
                       finished=data.get('finished_at'))
        if trajectory.exists():
            try:
                data = json.loads(trajectory.read_text())
                row.update(steps=len(data.get('steps', [])), metrics=data.get('final_metrics'))
            except (OSError, ValueError):
                row['trajectory'] = 'being written'
        print(json.dumps(row))
