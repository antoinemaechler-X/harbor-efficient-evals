"""Read-only inventory of public result files and two purposively chosen traces."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/'research/cache'


def run():
    result={'scope':'data availability and schema audit; not a representative efficacy experiment',
            'swebench_runs':[], 'trace_samples':[]}
    for idx in range(3):
        rows=json.loads((CACHE/f'swe-run-{idx}-details.json').read_text())
        costs=np.array([v['cost'] for v in rows.values()])
        calls=np.array([v['api_calls'] for v in rows.values()])
        result['swebench_runs'].append({'file':f'swe-run-{idx}-details.json',
            'tasks':len(rows),'resolved_rate':float(np.mean([v['resolved'] for v in rows.values()])),
            'total_reported_cost_usd':float(costs.sum()),
            'cost_quantiles_p10_p50_p90':np.quantile(costs,[.1,.5,.9]).tolist(),
            'api_call_quantiles_p10_p50_p90':np.quantile(calls,[.1,.5,.9]).tolist(),
            'per_step_metrics_available_in_this_file':False})
    rows=[json.loads(line) for line in (CACHE/'tracebench-manifest.jsonl').read_text().splitlines()]
    result['tracebench']={'rows':len(rows),'agents':dict(Counter(r['agent'] for r in rows)),
        'models':dict(Counter(r['model'] for r in rows)),
        'missing_artifacts':sum(not r.get('artifact_path') for r in rows),
        'warning':'Full manifest still needs provenance/task-version and selection audit; verified split is selected on errors.'}
    for tag in ['success','failure']:
        path=CACHE/f'tracebench-terminus-{tag}.tar.zst'
        members=subprocess.check_output(['tar','-tf',str(path)],text=True).splitlines()
        debug=next(m for m in members if m.endswith('/episode-0/debug.json'))
        raw=json.loads(subprocess.check_output(['tar','-xOf',str(path),debug]))
        result['trace_samples'].append({'file':path.name,'selection':'first matching >=20-step Terminus2 run by outcome',
            'archive_members':len(members),
            'has_atif_trajectory_json':any(m.endswith('/trajectory.json') for m in members),
            'episode_debug_keys':list(raw) if isinstance(raw,dict) else None,
            'episode_debug_value_types':{k:type(v).__name__ for k,v in raw.items()} if isinstance(raw,dict) else None,
            'note':'Legacy episode logs require normalization; no code from archives executed.'})
    out=ROOT/'experiments/data-audits/results/public_data_audit.json'
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':run()
