"""Extract published score heatmap, preserving missing cells. No inference."""
import csv
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT/'research/cache/programbench-audit-2026-10-12'
OUT = Path(__file__).resolve().parent/'results/2026-10-12'


def run():
    if OUT.exists():
        raise FileExistsError('Preserve completed evidence; choose a new output directory')
    html = (CACHE/'tasks.html').read_text()
    prefix = 'var hm = '
    assert html.count(prefix) == 1
    data, _ = json.JSONDecoder().raw_decode(html.split(prefix, 1)[1])
    models, tasks, matrix = data['models'], data['tasks'], data['matrix']
    assert len(models) == len(set(models)) == len(matrix) == 25
    assert len(tasks) == len({t['id'] for t in tasks}) == 200
    assert all(len(row) == 200 for row in matrix)
    assert all(v is None or isinstance(v,(int,float)) and 0 <= v <= 1 for row in matrix for v in row)
    OUT.mkdir(parents=True)
    for kind in ['partial', 'near_resolved']:
        with (OUT/(kind+'_observed.csv')).open('x',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['task_id']+models)
            for j, task in enumerate(tasks):
                writer.writerow([task['id']]+[None if matrix[i][j] is None else
                    matrix[i][j] if kind=='partial' else int(matrix[i][j]>=.95)
                    for i in range(len(models))])
    sources=[]
    for file,url in [
        ('tasks.html','https://programbench.com/tasks/'),
        ('submissions-tree.json','https://api.github.com/repos/ProgramBench/submissions/git/trees/c19e570f64719c8326ccdcc7af803447cb89d1a6?recursive=1'),
        ('registry/scripts/compile_leaderboard.py','https://github.com/ProgramBench/submissions/blob/c19e570f64719c8326ccdcc7af803447cb89d1a6/scripts/compile_leaderboard.py'),
        ('registry/README.md','https://github.com/ProgramBench/submissions/blob/c19e570f64719c8326ccdcc7af803447cb89d1a6/README.md')]:
        p=CACHE/file;sources.append(dict(url=url,path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    audit=dict(date='2026-10-12',status='published_heatmap_extracted_not_submission_reproduction',
        n_tasks=200,n_conditions=25,n_numeric_cells=4980,n_missing_cells=20,
        complete_conditions=[m for m,row in zip(models,matrix) if all(v is not None for v in row)],
        counts={m:sum(v is not None for v in row) for m,row in zip(models,matrix)},
        sources=sources,source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        conditions_contain_muse_wonder=False,paid_model_calls=0,
        limitations=[
            'Published partial test-pass rates are thresholded at>=.95 for a candidate near-resolved endpoint, matching the registry definition.',
            'The20missingcellsremainblank; official200denominator treats missing submissions as unsuccessful, but their causes are not audited here.',
            'Manifest/attempt identity, mini-swe-agent versions and ignored-test changes still need auditing before FAQ replay.',
            'Condition labels include reasoning levels and model aliases; group-held-out model families are needed.',
            'No trial timestamps were verified; no measured mean runtime is available from this extraction.',
            'No raw per-test reports, trajectories or executable evaluation were run.',
            'The documented website data/leaderboard.json path returned404; extraction uses the actual published heatmap.',
        ],outputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('*.csv')})
    (OUT/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    (ROOT/'research/sources/programbench-audit-2026-10-12.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(json.dumps({k:v for k,v in audit.items() if k in ['n_tasks','n_conditions','n_numeric_cells','n_missing_cells','complete_conditions']},indent=2))


if __name__=='__main__':
    run()
