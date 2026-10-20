"""Exact task/attempt variance decomposition for cached Marin pass@128 counts.

Target: mean of an already-recorded finite N-task x128-binary-attempt bank.
Counts suffice for design variances; no claim that c/128 equals true success p.
No source code from the archive is executed and no network/inference is used.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
import tarfile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def write_csv(path, rows):
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def variance_components(means, within_variances, task_count, attempts_per_task,
                        population_attempts, prediction=None):
    """Two-stage SRSWOR, with independent within-task attempt samples.

    Stage one samples tasks. Stage two samples recorded attempts from each
    sampled task. within_variances uses ddof=1 over the M recorded labels.
    """
    means = np.asarray(means, dtype=float)
    within_variances = np.asarray(within_variances, dtype=float)
    population = len(means)
    n, r, M = task_count, attempts_per_task, population_attempts
    if means.ndim != 1 or within_variances.shape != means.shape or population < 2:
        raise ValueError('Need at least two task means with aligned within-task variances')
    if not 1 <= n <= population or not 1 <= r <= M or M < 2:
        raise ValueError('Sample sizes must fit task and recorded-attempt populations')
    residual = means if prediction is None else means - np.asarray(prediction)
    task_variance = np.var(residual, ddof=1)
    within_average = within_variances.mean()
    task_component = (1-n/population) * task_variance/n
    attempt_component = (1-r/M) * within_average/(n*r)
    return float(task_component), float(attempt_component)


def history_prediction(history):
    f = history.mean(axis=1)
    pseudo = (history.sum(axis=1, keepdims=True)-history)/(history.shape[1]-1)
    pcenter = pseudo-pseudo.mean(axis=0)
    ycenter = history-history.mean(axis=0)
    denominator = np.sum(pcenter**2)
    lam = float(np.clip(np.sum(pcenter*ycenter)/denominator, 0, 1)) if denominator else 0.
    return f, lam


def load_count_bank():
    audit_path = ROOT/'experiments/historical-replay/results/delphi_pass128_feasibility.json'
    audit = json.loads(audit_path.read_text())
    archive_path = ROOT/audit['archive']
    if hashlib.sha256(archive_path.read_bytes()).hexdigest() != audit['archive_sha256']:
        raise ValueError('Archive changed since source audit')
    names, counts, sources = [], [], []
    with tarfile.open(archive_path, 'r:gz') as archive:
        for source in audit['models']:
            if not source['aggregate_matches'] or not source['gold_sequence_matches_doc_id_anchor']:
                raise ValueError('Candidate did not pass source audit')
            blob = archive.extractfile(source['member']).read()
            if hashlib.sha256(blob).hexdigest() != source['sample_sha256']:
                raise ValueError('Member changed since source audit')
            rows = [json.loads(line) for line in blob.splitlines()]
            if len(rows) != 1319 or any(row['n'] != 128 or not 0 <= row['c_flex'] <= 128 for row in rows):
                raise ValueError('Incomplete or invalid count data')
            names.append(source['model'])
            counts.append([row['c_flex'] for row in rows])
            sources.append(source)
    return names, np.array(counts, dtype=int).T, audit, sources, audit_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=HERE/'results/2026-10-11')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve existing evidence; select a new output directory')
    args.output.mkdir(parents=True)
    names, counts, audit, sources, audit_path = load_count_bank()
    N, M = len(counts), 128
    means = counts/M
    within = M/(M-1)*means*(1-means)
    write_csv(args.output/'flexible_success_counts.csv',
              [dict(source_row=i, **{name:int(counts[i,j]) for j,name in enumerate(names)}) for i in range(N)])
    rows, components = [], []
    for target, model in enumerate(names):
        historical = np.delete(means, target, axis=1)
        f, lam = history_prediction(historical)
        y, w = means[:,target], within[:,target]
        for method, prediction in [('unassisted',np.zeros(N)),
                                   ('historical_mean_unit',f),
                                   ('historical_mean_power',lam*f)]:
            between = np.var(y-prediction, ddof=1)
            within_average = w.mean()
            components.append(dict(model=model, method=method, tasks=N, recorded_attempts_per_task=M,
                                   recorded_mean=y.mean(), historical_lambda=lam,
                                   task_residual_variance=between,
                                   mean_within_task_variance=within_average,
                                   equal_budget_distinct_task_coefficient=between-within_average/M,
                                   item_alignment='Single-model decomposition needs no cross-model alignment; historical correction uses inferred source order'))
            designs=[('fixed_task_count',100,r,100*r) for r in [1,3,8,32,128]]
            designs += [('task_census',N,r,N*r) for r in [1,3,8,32,128]]
            designs += [('equal_attempt_budget',B//r,r,B) for B in [384,1152] for r in [1,3,8,32,128]]
            for design,n,r,B in designs:
                if n>N or n*r != B:
                    raise ValueError('This declared budget grid should be exactly feasible')
                vt,va = variance_components(y,w,n,r,M,prediction)
                plain_t,plain_a = variance_components(y,w,n,r,M)
                total=vt+va
                rows.append(dict(model=model,method=method,design=design,tasks_sampled=n,
                                 attempts_per_sampled_task=r,total_recorded_labels=B,
                                 task_component=vt,attempt_component=va,total_variance=total,
                                 exact_rmse=np.sqrt(total),within_attempt_fraction=va/total if total else 0.,
                                 variance_ratio_to_unassisted=total/(plain_t+plain_a) if plain_t+plain_a else 0.))
    write_csv(args.output/'model_components.csv',components)
    write_csv(args.output/'design_variances.csv',rows)
    groups=sorted({(r['method'],r['design'],r['tasks_sampled'],r['attempts_per_sampled_task']) for r in rows})
    summary=[]
    for method,design,n,r in groups:
        group=[x for x in rows if (x['method'],x['design'],x['tasks_sampled'],x['attempts_per_sampled_task'])==(method,design,n,r)]
        values=lambda k:np.array([x[k] for x in group])
        summary.append(dict(method=method,design=design,tasks_sampled=n,attempts_per_sampled_task=r,
                            total_recorded_labels=n*r,models=len(group),
                            median_exact_rmse=np.median(values('exact_rmse')),
                            min_exact_rmse=min(values('exact_rmse')),max_exact_rmse=max(values('exact_rmse')),
                            median_within_attempt_fraction=np.median(values('within_attempt_fraction')),
                            median_variance_ratio_to_unassisted=np.median(values('variance_ratio_to_unassisted')),
                            min_variance_ratio_to_unassisted=min(values('variance_ratio_to_unassisted')),
                            max_variance_ratio_to_unassisted=max(values('variance_ratio_to_unassisted'))))
    write_csv(args.output/'summary.csv',summary)
    manifest=dict(date_local='2026-10-11',date_utc='2026-10-12',python=platform.python_version(),numpy=np.__version__,
                  question='How much uncertainty comes from selecting tasks versus selecting recorded attempts within tasks?',
                  estimand='Mean of the fixed observed N=1319 task x M=128 binary-attempt bank for each model. c/128 is not treated as a true success probability.',
                  sampling='SRSWOR n tasks; independently SRSWOR r recorded binary attempts within each selected task.',
                  computation='Exact design variances from success counts; no Monte Carlo replay, model inference, or new downloads.',
                  protocols=sources[0]['protocol'],models=names,source_audit=str(audit_path.relative_to(ROOT)),
                  archive_sha256=audit['archive_sha256'],archive_url=audit['url'],revision=audit['revision'],
                  input_sha256={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in [Path(__file__),audit_path]},
                  cross_model_identity_caveat=audit['alignment'],
                  outcome='Flexible extraction success counts; formatting-sensitive low base-model scores; not a Harbor agent benchmark.',
                  sources=sources,paid_model_calls=0,cloud_jobs=0)
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(models=len(names),tasks=N,recorded_attempts_per_task=M,result_rows=len(rows))))


if __name__=='__main__':
    main()
