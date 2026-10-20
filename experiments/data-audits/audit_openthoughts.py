"""Audit public trace files without treating conversation episodes as attempts.

Requires pyarrow. Run from the repository root after downloading artifacts.
Unknown/error outcomes remain strings; no missing value is converted to failure.
"""
import collections
import csv
import json
import math
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'research/cache/openthoughts-audit'
OUT = ROOT / 'experiments/data-audits/results'
OUT.mkdir(exist_ok=True)
summaries, trials = [], []
for folder in sorted(CACHE.glob('DCAgent2__*')):
    meta = json.loads((folder / 'metadata.json').read_text())
    groups = collections.defaultdict(list)
    row_count = 0
    for path in sorted(folder.glob('*.parquet')):
        parquet = pq.ParquetFile(path)
        columns = [c for c in ['model', 'task', 'run_id', 'trial_name', 'result', 'agent']
                   if c in parquet.schema_arrow.names]
        rows = parquet.read(columns=columns).to_pylist()
        row_count += len(rows)
        for row in rows:
            key = (row.get('model'), row.get('run_id'), row.get('trial_name'))
            groups[key].append(row)
    local = []
    for (model, run, trial), rows in groups.items():
        tasks = {r.get('task') for r in rows}
        outcomes = {str(r['result']) for r in rows if r.get('result') is not None}
        assert len(tasks) == 1, (folder, trial, tasks)
        result = next(iter(outcomes)) if len(outcomes) == 1 else ''
        try:
            score = float(result)
            if not math.isfinite(score):
                score = ''
        except ValueError:
            score = ''
        local.append(dict(repo=meta['id'], revision=meta['sha'], model=model,
                          run_id=run, trial_name=trial, task=next(iter(tasks)),
                          result=result, score=score, episode_rows=len(rows),
                          conflicting_results=len(outcomes)>1))
    counts = collections.Counter(r['task'] for r in local)
    summaries.append(dict(repo=meta['id'], revision=meta['sha'], rows=row_count,
                          trials=len(local), tasks=len(counts),
                          models=sorted({r['model'] for r in local}),
                          attempts_per_task_histogram=dict(collections.Counter(counts.values())),
                          outcomes=dict(collections.Counter(r['result'] for r in local)),
                          conflicting_trials=sum(r['conflicting_results'] for r in local)))
    trials.extend(local)

with (OUT/'openthoughts_trials.csv').open('w') as f:
    writer = csv.DictWriter(f, fieldnames=list(trials[0]))
    writer.writeheader(); writer.writerows(trials)
bank = [s for s in summaries if '/eval-laion_100k_' in s['repo'] and s['trials']]
sets = [{r['task'] for r in trials if r['repo']==s['repo']} for s in bank]
scored_sets = [{r['task'] for r in trials if r['repo']==s['repo'] and r['score']!=''} for s in bank]
audit = dict(repositories=summaries, downloaded_bytes=sum(p.stat().st_size for p in CACHE.glob('*/*.parquet')),
             ablation_bank=dict(repositories=len(bank), models=len({m for s in bank for m in s['models']}),
                                trials=sum(s['trials'] for s in bank),
                                shared_tasks=len(set.intersection(*sets)) if sets else 0,
                                shared_tasks_with_numeric_score=len(set.intersection(*scored_sets)) if scored_sets else 0))
(OUT/'openthoughts_audit.json').write_text(json.dumps(audit,indent=2))
cells = collections.defaultdict(list)
for row in trials:
    if '/eval-laion_100k_' in row['repo']:
        cells[(row['model'], row['task'])].append(row)
with (OUT/'openthoughts_model_task_counts.csv').open('w') as f:
    writer = csv.writer(f)
    writer.writerow(['model', 'task', 'attempts', 'numeric_scores', 'successes',
                     'agent_timeouts', 'summarization_timeouts'])
    for (model, task), rows in sorted(cells.items()):
        writer.writerow([model, task, len(rows), sum(r['score']!='' for r in rows),
                         sum(r['score']==1.0 for r in rows),
                         sum(r['result']=='AgentTimeoutError' for r in rows),
                         sum(r['result']=='SummarizationTimeoutError' for r in rows)])
print(json.dumps({k:v for k,v in audit.items() if k!='repositories'},indent=2))
for s in summaries:
    print(s['repo'],s['trials'],s['tasks'],s['attempts_per_task_histogram'],s['outcomes'], 'conflicts',s['conflicting_trials'])
