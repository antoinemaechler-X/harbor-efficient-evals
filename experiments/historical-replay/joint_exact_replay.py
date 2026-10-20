"""Exact two-stratum Neyman confidence-region inversion by likelihood ratio.

Finite hypergeometric model, nuisance parameters K1,K2; enumerate each null's
observation law and project its accepted region onto total successes K1+K2.
The statistical construction is exact; arithmetic here is double precision,
with a conservative 1e-10 probability guard and independent combinatorial audit.
"""
import argparse
import csv
import hashlib
import json
from math import comb, lgamma
from pathlib import Path
import time

import numpy as np

from exact_partition_replay import exact_bounds, load_normalized_swe, partition_history
from replay import HERE, ROOT, write_csv


def logcomb(N, k):
    return lgamma(N+1)-lgamma(k+1)-lgamma(N-k+1)


def hypergeom_table(N, n):
    """Rows K=0..N, columns k=0..n; impossible observations have exact zero."""
    table = np.zeros((N+1, n+1))
    combinatorial = np.zeros_like(table)
    denominator = comb(N, n)
    for K in range(N+1):
        for k in range(max(0, n-(N-K)), min(n, K)+1):
            table[K, k] = np.exp(logcomb(K, k)+logcomb(N-K, n-k)-logcomb(N, n))
            combinatorial[K, k] = comb(K, k)*comb(N-K, n-k)/denominator
    raw_mass_error = float(np.max(np.abs(table.sum(axis=1)-1)))
    table /= table.sum(axis=1, keepdims=True)
    return table, combinatorial, raw_mass_error


def joint_interval_table(N1, n1, N2, n2, alpha=.05):
    if not (0 < alpha < 1 and 0 <= n1 <= N1 and 0 <= n2 <= N2):
        raise ValueError('Invalid finite-bank design')
    p1, exact1, raw_error1 = hypergeom_table(N1, n1)
    p2, exact2, raw_error2 = hypergeom_table(N2, n2)
    # sup_{K1,K2} p(x1,x2) factorizes because each K is unrestricted.
    with np.errstate(divide='ignore'):
        loglr1 = np.log(p1/p1.max(axis=0))
        loglr2 = np.log(p2/p2.max(axis=0))
    lower = np.full((n1+1, n2+1), N1+N2+1, dtype=int)
    upper = np.full_like(lower, -1)
    minimum_region_coverage = 1.
    maximum_rejection_probability = 0.
    guard = 1e-10
    for K1 in range(N1+1):
        for K2 in range(N2+1):
            probability = np.outer(p1[K1], p2[K2]).ravel()
            loglr = (loglr1[K1, :, None]+loglr2[K2, None, :]).ravel()
            support = probability > 0
            ordering = np.argsort(loglr[support], kind='stable')
            sorted_ratio = loglr[support][ordering]
            cumulative = np.cumsum(probability[support][ordering])
            boundary = int(np.searchsorted(cumulative, max(0., alpha-guard), side='right'))
            cutoff = sorted_ratio[boundary]
            # Accept the whole boundary tie, and numerical neighbors. Merging
            # near-ties can only enlarge this candidate's acceptance region.
            accepted = (loglr >= cutoff-1e-10) & support
            exact_probability = np.outer(exact1[K1], exact2[K2]).ravel()
            actual_coverage = float(exact_probability[accepted].sum())
            minimum_region_coverage = min(minimum_region_coverage, actual_coverage)
            maximum_rejection_probability = max(maximum_rejection_probability, float(exact_probability[~accepted].sum()))
            mask = accepted.reshape(lower.shape)
            lower[mask] = np.minimum(lower[mask], K1+K2)
            upper[mask] = np.maximum(upper[mask], K1+K2)
    if np.any(upper < lower):
        raise AssertionError('Every observable count pair must have an accepted null')
    # Exhaustively validate projected interval coverage under every candidate
    # using PMFs built independently from exact integer combinations.
    minimum_interval_coverage = 1.
    for K1 in range(N1+1):
        for K2 in range(N2+1):
            included = (lower <= K1+K2) & (K1+K2 <= upper)
            coverage = float(np.outer(exact1[K1], exact2[K2])[included].sum())
            minimum_interval_coverage = min(minimum_interval_coverage, coverage)
    validation = dict(
        candidates=(N1+1)*(N2+1), observations=(n1+1)*(n2+1),
        minimum_candidate_region_coverage=minimum_region_coverage,
        minimum_candidate_projected_interval_coverage=minimum_interval_coverage,
        maximum_candidate_rejection_probability=maximum_rejection_probability,
        lgamma_raw_mass_error=max(raw_error1, raw_error2),
        maximum_pmf_difference_vs_exact_integer_combinations=float(max(np.max(np.abs(p1-exact1)), np.max(np.abs(p2-exact2)))),
        probability_guard=guard, log_likelihood_ratio_tie_tolerance=1e-10)
    if minimum_region_coverage < 1-alpha-1e-12 or minimum_interval_coverage < 1-alpha-1e-12:
        raise AssertionError(validation)
    return lower, upper, validation


def replay(lower, upper, repetitions, seed):
    bank = load_normalized_swe()
    rows = []
    for target, name in enumerate(bank['models']):
        history = bank['labels'][:, [i for i in range(len(bank['models'])) if i != target]]
        groups, _ = partition_history(history, 2)
        if list(map(len, groups)) != [250, 250]:
            raise ValueError('This replay prespecifies two 250-item strata')
        y = bank['labels'][:, target]
        key = f'{seed}|swe_v2|leave_model_out|{name}'.encode()
        rng = np.random.default_rng(int.from_bytes(hashlib.sha256(key).digest()[:8], 'little'))
        keys = rng.random((repetitions, 500))
        srs_successes = y[np.argsort(keys, axis=1)[:, :100]].sum(axis=1).astype(int)
        successes = np.stack([y[g[np.argsort(keys[:, g], axis=1)[:, :50]]].sum(axis=1).astype(int) for g in groups], axis=1)
        srs = exact_bounds(500, [500], [100], srs_successes[:, None])
        bonferroni = exact_bounds(500, [250, 250], [50, 50], successes)
        joint = (lower[successes[:, 0], successes[:, 1]]/500,
                 upper[successes[:, 0], successes[:, 1]]/500)
        baseline_width = srs[1]-srs[0]
        bonferroni_width = bonferroni[1]-bonferroni[0]
        for method, (lo, hi) in [('uniform', srs), ('bonferroni_h2', bonferroni), ('joint_lr_h2', joint)]:
            width = hi-lo
            difference = width-baseline_width
            paired_bonferroni = width-bonferroni_width
            rows.append(dict(bank='swe_v2', target=name, n=100, population=500,
                             method=method, repetitions=repetitions,
                             coverage=float(np.mean((lo <= y.mean()+1e-12) & (y.mean() <= hi+1e-12))),
                             mean_width=float(width.mean()),
                             width_ratio_to_srs=float(width.mean()/baseline_width.mean()),
                             paired_width_difference_srs=float(difference.mean()),
                             paired_difference_srs_mc_se=float(difference.std(ddof=1)/np.sqrt(repetitions)),
                             paired_width_difference_bonferroni=float(paired_bonferroni.mean()),
                             paired_difference_bonferroni_mc_se=float(paired_bonferroni.std(ddof=1)/np.sqrt(repetitions))))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-tag', default='2026-10-11-joint-exact')
    parser.add_argument('--repetitions', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=20261011)
    args = parser.parse_args()
    output = HERE/'results'/args.output_tag
    if output.exists():
        raise FileExistsError(f'Preserving completed evidence: {output}')
    output.mkdir()
    started = time.perf_counter()
    lower, upper, validation = joint_interval_table(250, 50, 250, 50)
    validation['table_build_and_full_audit_seconds'] = time.perf_counter()-started
    write_csv(output/'interval_table.csv', [dict(x1=x1, x2=x2, lower_total=int(lower[x1,x2]), upper_total=int(upper[x1,x2]))
                                          for x1 in range(51) for x2 in range(51)])
    rows = replay(lower, upper, args.repetitions, args.seed)
    write_csv(output/'replay.csv', rows)
    summary = []
    for method in ['uniform', 'bonferroni_h2', 'joint_lr_h2']:
        selected = [r for r in rows if r['method'] == method]
        summary.append(dict(method=method, targets=len(selected),
                            mean_width=float(np.mean([r['mean_width'] for r in selected])),
                            median_width_ratio=float(np.median([r['width_ratio_to_srs'] for r in selected])),
                            targets_narrower_than_srs=sum(r['width_ratio_to_srs'] < 1 for r in selected),
                            mean_coverage=float(np.mean([r['coverage'] for r in selected])),
                            minimum_coverage=min(r['coverage'] for r in selected)))
    write_csv(output/'summary.csv', summary)
    (output/'validation.json').write_text(json.dumps(validation, indent=2)+'\n')
    sources = [Path(__file__), HERE/'exact_partition_replay.py', HERE/'replay.py',
               HERE/'results/swe_v2_outcomes.csv', ROOT/'experiments/statistical-audits/exact_binary_audit.py']
    manifest = dict(date_local='2026-10-11', date_utc='2026-10-12', seed=args.seed,
                    repetitions=args.repetitions, design='SRSWOR50 in each of two historical-score-sorted250-item strata; leave-one-model-out',
                    construction='Neyman confidence-region inversion using null PMF / unconstrained MLE PMF likelihood-ratio ordering; accept boundary ties; project region onto K1+K2 and take interval hull',
                    guarantee='Per-design fixed-budget coverage at least95% in finite binary bank model; no optional stopping, simultaneous comparison, novelty, or optimal width claim',
                    numerical_audit='All63001candidate nulls validated independently with exact integer combinations converted to float; tiny-bank rational tests',
                    cost='CPU-only; existing outcomes; no downloads or paid calls',
                    sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps(dict(validation=validation, summary=summary), indent=2))


if __name__ == '__main__':
    main()
