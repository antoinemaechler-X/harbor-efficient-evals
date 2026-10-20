"""Offline full SWE-bench outcome replay; no agent execution or paid calls.

Freeze historical predictors on each common task bank, then compare the full
bank with prespecified random 500-task subbanks using identical history rows.
Exact variance isolates finite-population size from changes in predictor fit.
FAQ comparisons import the existing tested NumPy adaptation, not new FAQ code.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'experiments/historical-replay'))
from replay import historical_design
sys.path.insert(0, str(ROOT / 'experiments/batched-faq-replay'))
from batched_faq import fit_factors, replay as faq_replay


def save_csv(path, rows):
    if not rows:
        return
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seed_for(seed, *parts):
    return int.from_bytes(hashlib.sha256('|'.join(map(str, (seed, *parts))).encode()).digest()[:8], 'little')


def load_matrix(path):
    with path.open() as stream:
        reader = csv.reader(stream)
        header = next(reader)
        rows = list(reader)
    if header[0] != 'task_id' or len(set(header)) != len(header):
        raise ValueError('Expected task_id followed by unique condition columns')
    ids = [row[0] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate task identity')
    values = np.array([[float(x) if x.strip() else np.nan for x in row[1:]] for row in rows])
    if values.ndim != 2 or values.shape[1] != len(header)-1:
        raise ValueError('Outcome rows must match the header width')
    if not np.all(np.isnan(values) | np.isin(values, [0, 1])):
        raise ValueError('Only explicit binary labels or missing values are accepted')
    return ids, header[1:], values


def common_bank(ids, names, values, selected):
    """Report exclusions explicitly; do not silently redefine the population."""
    columns = [names.index(name) for name in selected]
    complete = np.isfinite(values[:, columns]).all(axis=1)
    if complete.sum() < 500:
        raise ValueError('Fewer than 500 explicitly observed tasks in this cohort')
    return [ids[i] for i in np.flatnonzero(complete)], values[complete][:, columns], [ids[i] for i in np.flatnonzero(~complete)]


def subbanks(population, count, seed):
    if population < 500:
        raise ValueError('This size comparison requires at least 500 tasks')
    result = [('full', -1, np.arange(population))]
    for index in range(count):
        rng = np.random.default_rng(seed_for(seed, 'subbank', population, index))
        result.append(('random_500', index, np.sort(rng.choice(population, 500, replace=False))))
    return result


def history_indices(names, target, scenario, chronology_exclusions=()):
    if scenario == 'leave_condition_out':
        return [i for i in range(len(names)) if i != target]
    if scenario == 'earlier_submissions_only':
        if names[target] in chronology_exclusions:
            return []
        target_date = names[target][:8]
        return [i for i, name in enumerate(names)
                if name[:8] < target_date and name not in chronology_exclusions]
    raise ValueError('Unknown history rule')


def srs_variance(y, prediction, n):
    y, prediction = np.asarray(y), np.asarray(prediction)
    if y.ndim != 1 or prediction.shape != y.shape or not 2 <= n <= len(y):
        raise ValueError('Invalid complete bank or sample size')
    return float((1-n/len(y))*np.var(y-prediction, ddof=1)/n)


def frozen_replay(y, prediction, n, uniforms):
    """No selection can inspect y: shared independent random task keys."""
    chosen = np.argsort(uniforms, axis=1)[:, :n]
    residuals = y[chosen]-prediction[chosen]
    estimates = prediction.mean()+residuals.mean(axis=1)
    variance = (1-n/len(y))*residuals.var(axis=1, ddof=1)/n
    errors = estimates-y.mean()
    return dict(rmse=float(np.sqrt(np.mean(errors**2))), bias=float(errors.mean()),
                normal_coverage=float(np.mean(np.abs(errors) <= 1.959963984540054*np.sqrt(variance)+1e-12)),
                normal_mean_full_width=float(np.mean(2*1.959963984540054*np.sqrt(variance))))


def run_frozen(cohort, names, labels, args):
    exact, simulated, diagnostics = [], [], []
    banks = subbanks(len(labels), args.subbanks, args.seed)
    for scenario in ('leave_condition_out', 'earlier_submissions_only'):
        for target, name in enumerate(names):
            history = history_indices(names, target, scenario, args.excluded_chronology)
            if len(history) < 2:
                continue
            # Fit on historical outcomes only. Freeze this same prediction for
            # all size comparisons; using fewer tasks does not refit the model.
            f, lam, _, _ = historical_design(labels[:, history])
            y = labels[:, target]
            diagnostics.append(dict(cohort=cohort, scenario=scenario, target=name,
                                    history_count=len(history), history='|'.join(names[i] for i in history),
                                    full_population=len(y), score=float(y.mean()),
                                    prediction_mean=float(f.mean()), lambda_history=lam,
                                    uncorrected_bias=float(f.mean()-y.mean())))
            for bank_name, subset_seed, indices in banks:
                yy, ff = y[indices], f[indices]
                N = len(yy)
                budgets = sorted(set([100, 400, math.floor(.2*N)]))
                methods = [('uniform_srs', np.zeros(N)), ('historical_unit_srs', ff), ('historical_power_srs', lam*ff)]
                for B in budgets:
                    reference = srs_variance(yy, np.zeros(N), B)
                    for method, prediction in methods:
                        variance = srs_variance(yy, prediction, B)
                        exact.append(dict(cohort=cohort, scenario=scenario, target=name, history_count=len(history),
                                          bank=bank_name, subbank_index=subset_seed, population=N, labels=B,
                                          sample_fraction=B/N, method=method, bank_score=float(yy.mean()),
                                          exact_variance=variance, exact_rmse=math.sqrt(variance),
                                          variance_ratio_to_uniform=variance/reference if reference else None))
                    # Coverage is only a diagnostic on full and first random
                    # subbank; remaining size comparisons use exact variance.
                    if subset_seed not in (-1, 0):
                        continue
                    rng = np.random.default_rng(seed_for(args.seed, cohort, scenario, name, bank_name, subset_seed, B))
                    keys = rng.random((args.repetitions, N))
                    for method, prediction in methods:
                        simulated.append(dict(cohort=cohort, scenario=scenario, target=name,
                                              bank=bank_name, subbank_index=subset_seed, population=N, labels=B,
                                              method=method, repetitions=args.repetitions,
                                              **frozen_replay(yy, prediction, B, keys)))
        print(f'Frozen completed: {cohort}, {scenario}', flush=True)
    return exact, simulated, diagnostics


def run_faq(cohort, names, labels, args):
    """Bounded sensitivity: last up to five submissions, held out from history.

    Selection uses dates/names only, before inspecting method performance.
    Historical rows can include later submissions: this is cross-sectional,
    with chronological transfer assessed separately by the frozen comparison.
    """
    metrics, fits = [], []
    banks = [b for b in subbanks(len(labels), 1, args.seed)]
    targets = sorted(range(len(names)), key=lambda j: names[j])[-args.faq_targets:]
    for target in targets:
        history = [i for i in range(len(names)) if i != target]
        if len(history) < 2:
            continue
        U, V, covariance, fit = fit_factors(labels[:, history].T, rank=2, epochs=2000)
        fits.append(dict(cohort=cohort, target=names[target], history_count=len(history), **fit))
        for bank_name, subset_seed, indices in banks:
            y, vv = labels[indices, target], V[indices]
            # No USD costs are available here. Ones mean observed task-attempt
            # units; existing helper's cost-named columns are renamed below.
            costs = np.ones(len(indices))
            for B in (100, 400):
                policies = [
                    ('uniform_with_replacement', B, dict(uniform=True)),
                    ('frozen_prediction_uniform', B, dict(prediction_uniform=True, adapt=False)),
                    ('faq_sequential', 1, {}),
                    ('faq_batch20_scheduled', 20, dict(schedule_within_batch=True)),
                    ('faq_preplanned_initial', B, {}),
                    ('faq_preplanned_scheduled', B, dict(schedule_within_batch=True)),
                ]
                rng_seed = seed_for(args.seed, cohort, names[target], bank_name, B)
                for method, batch, options in policies:
                    result, _ = faq_replay(y, costs, U, vv, covariance, budget=B, batch_size=batch,
                                           repetitions=args.faq_repetitions, seed=rng_seed, **options)
                    result['mean_distinct_fraction'] = result.pop('mean_cached_replay_cost_fraction')
                    result['draw_fraction'] = result.pop('mean_charge_each_draw_cost_fraction')
                    metrics.append(dict(cohort=cohort, target=names[target], history_count=len(history),
                                        bank=bank_name, subbank_index=subset_seed, population=len(y),
                                        method=method, **result))
                print(f'FAQ completed: {cohort}, {names[target]}, {bank_name}, B={B}', flush=True)
    return metrics, fits


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--outcomes', type=Path, default=HERE/'results/outcomes.csv')
    parser.add_argument('--cohorts', type=Path, required=True,
                        help='JSON mapping cohort names to condition column names, frozen after source audit.')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repetitions', type=int, default=1000)
    parser.add_argument('--subbanks', type=int, default=20)
    parser.add_argument('--faq-repetitions', type=int, default=200)
    parser.add_argument('--faq-targets', type=int, default=5)
    parser.add_argument('--skip-faq', action='store_true')
    parser.add_argument('--faq-cohorts', nargs='*', help='Restrict costly FAQ sensitivity to these prespecified cohorts.')
    parser.add_argument('--chronology-exclusions', type=Path,
                        help='JSON list or mapping of condition names with unreliable submission chronology.')
    parser.add_argument('--endpoint', choices=['submission_score', 'observed_intersection'], default='submission_score')
    parser.add_argument('--seed', type=int, default=20261012)
    args = parser.parse_args()
    if min(args.repetitions, args.faq_repetitions) < 2 or min(args.subbanks, args.faq_targets) < 1:
        raise ValueError('Positive design counts and at least two repetitions required')
    if args.output.exists():
        raise FileExistsError('Use a new output directory; preserve completed evidence')
    ids, names, values = load_matrix(args.outcomes)
    cohorts = json.loads(args.cohorts.read_text())
    if args.faq_cohorts and not set(args.faq_cohorts) <= set(cohorts):
        raise ValueError('Unknown FAQ cohort')
    args.excluded_chronology = (list(json.loads(args.chronology_exclusions.read_text()))
                               if args.chronology_exclusions else [])
    args.output.mkdir(parents=True)
    started = time.perf_counter()
    exact, simulated, diagnostics, faq, fits, inclusion = [], [], [], [], [], []
    for cohort, selected in cohorts.items():
        if len(selected) < 3 or len(set(selected)) != len(selected):
            raise ValueError('Each cohort needs at least three distinct condition columns')
        task_ids, bank, excluded = common_bank(ids, names, values, selected)
        inclusion.append(dict(cohort=cohort, condition_names=selected, task_ids=task_ids,
                              excluded_task_ids=excluded, population=len(task_ids), source_population=len(ids)))
        a,b,c = run_frozen(cohort, selected, bank, args)
        exact.extend(a); simulated.extend(b); diagnostics.extend(c)
        if not args.skip_faq and (args.faq_cohorts is None or cohort in args.faq_cohorts):
            a,b = run_faq(cohort, selected, bank, args)
            faq.extend(a); fits.extend(b)
    for filename, rows in [('exact_variances.csv',exact),('normal_diagnostics.csv',simulated),
                           ('history_diagnostics.csv',diagnostics),('faq_metrics.csv',faq),('factor_fits.csv',fits)]:
        save_csv(args.output/filename, rows)
    (args.output/'bank_identity.json').write_text(json.dumps(inclusion,indent=2)+'\n')
    sources=[Path(__file__),args.outcomes,args.cohorts,ROOT/'experiments/historical-replay/replay.py',
             ROOT/'experiments/batched-faq-replay/batched_faq.py']
    if args.chronology_exclusions:
        sources.append(args.chronology_exclusions)
    sources.extend(p for p in [args.outcomes.parent/'audit.json', args.outcomes.parent/'conditions.json'] if p.exists())
    manifest=dict(created_at_utc=datetime.now(timezone.utc).isoformat(),
                  config={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},
                  python=platform.python_version(),numpy=np.__version__,elapsed_seconds=time.perf_counter()-started,
                  source_hashes={str(p.resolve().relative_to(ROOT)):digest(p) for p in sources},
                  target=('Fixed recorded full-denominator submission-resolution indicator, including official nonresolution scoring of missing/error cases.'
                          if args.endpoint == 'submission_score' else
                          'Fixed recorded resolution on the explicitly reported common observed-status intersection; a selected population, not the full benchmark.'),
                  contracts=['All predictions and power tuning exclude the target column.',
                             'Earlier-submission sensitivity uses strictly earlier date prefixes, not a training-checkpoint claim.',
                             'Full historical predictor/factors frozen for both full and random500 subbanks; each targets its own bank mean.',
                             'SRS comparisons use distinct tasks. FAQ imports with-replacement cached-label semantics.',
                             'Normal intervals approximate; no optional stopping or live stochastic-success guarantee.',
                             'Task counts only; no monetary or runtime saving claim.'],paid_model_calls=0,cloud_jobs=0)
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(exact_rows=len(exact),normal_rows=len(simulated),faq_rows=len(faq),seconds=manifest['elapsed_seconds'])),flush=True)


if __name__ == '__main__':
    main()
