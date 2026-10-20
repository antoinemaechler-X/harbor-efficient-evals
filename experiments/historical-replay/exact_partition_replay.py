"""Paired fixed-budget exact intervals for two, three, or five historical strata.

All designs use leave-one-model-out histories, with no target-driven partition,
allocation, or tuning. Binary hypergeometric intervals target a saved finite bank.
This is an exact stratification baseline, not a prediction-powered interval.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from replay import HERE, ROOT, allocate, historical_design, load_stage_e, write_csv

sys.path.insert(0, str(ROOT / 'experiments/statistical-audits'))
from exact_binary_audit import hypergeometric_interval


def load_normalized_swe():
    """Read the already audited matrix without rewriting source evidence."""
    path = HERE / 'results/swe_v2_outcomes.csv'
    with path.open() as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames[1:]
        rows = list(reader)
    ids = [row['task_id'] for row in rows]
    labels = np.array([[float(row[name]) for name in names] for row in rows])
    if len(ids) != len(set(ids)) or not np.isin(labels, [0, 1]).all():
        raise ValueError('Expected unique task IDs and complete binary outcomes')
    return dict(name='swe_v2', ids=ids, models=names, labels=labels)


def partition_history(history, number):
    """Equal-sized score-ordered strata; stable input-ID order breaks ties."""
    if number not in (2, 3, 5) or len(history) < 2 * number:
        raise ValueError('Require 2, 3, or 5 strata with at least two items each')
    f, lam, _, _ = historical_design(history)
    groups = [np.sort(g) for g in np.array_split(np.argsort(f, kind='stable'), number)]
    pseudo = (history.sum(axis=1, keepdims=True) - history) / (history.shape[1] - 1)
    residuals = history - lam * pseudo
    proxy = np.maximum([np.var(residuals[g], axis=0, ddof=1).mean() for g in groups], 1e-4)
    return groups, proxy


def exact_bounds(population, sizes, counts, successes, alpha=.05):
    """Combine per-stratum success-count bounds; one row per randomization."""
    if sum(sizes) != population or len(sizes) != len(counts):
        raise ValueError('Stratum sizes must partition the population')
    successes = np.asarray(successes)
    if successes.ndim != 2 or successes.shape[1] != len(sizes):
        raise ValueError('Expected repetitions by strata success counts')
    lower = np.zeros(len(successes))
    upper = np.zeros(len(successes))
    for h, (size, count) in enumerate(zip(sizes, counts)):
        values = successes[:, h]
        lookup = {int(k): hypergeometric_interval(int(size), int(count), int(k), alpha/len(sizes))
                  for k in np.unique(values)}
        lower += [lookup[int(k)][0] for k in values]
        upper += [lookup[int(k)][1] for k in values]
    return lower/population, upper/population


def replay(banks, repetitions, seed, budgets):
    records = []
    for bank in banks:
        N = len(bank['labels'])
        for target, name in enumerate(bank['models']):
            history = bank['labels'][:, [i for i in range(len(bank['models'])) if i != target]]
            partitions = {h: partition_history(history, h) for h in (2, 3, 5)}
            # Every design is fully fixed before accessing held-out labels.
            designs = {}
            for n in budgets:
                methods = [('uniform', 1, [np.arange(N)], np.array([n]))]
                for h, (groups, proxy) in partitions.items():
                    sizes = [len(g) for g in groups]
                    methods.extend([
                        ('proportional', h, groups, allocate(sizes, n)),
                        ('guarded_neyman', h, groups, allocate(sizes, n, proxy, .5))])
                designs[n] = methods
            y = bank['labels'][:, target]
            key = f'{seed}|{bank["name"]}|leave_model_out|{name}'.encode()
            rng = np.random.default_rng(int.from_bytes(hashlib.sha256(key).digest()[:8], 'little'))
            # Shared iid task keys couple all designs. Within each disjoint
            # stratum the restricted key order is a uniform permutation.
            keys = rng.random((repetitions, N))
            orders = {1: [np.argsort(keys, axis=1)]}
            orders.update({h: [np.argsort(keys[:, g], axis=1) for g in groups]
                           for h, (groups, _) in partitions.items()})
            for n, methods in designs.items():
                baseline_width = None
                for method, h, groups, counts in methods:
                    successes = np.stack([y[g[order[:, :count]]].sum(axis=1).astype(int)
                                          for g, count, order in zip(groups, counts, orders[h])], axis=1)
                    lower, upper = exact_bounds(N, [len(g) for g in groups], counts, successes)
                    width = upper-lower
                    if baseline_width is None:
                        baseline_width = width
                    difference = width-baseline_width
                    coverage = (lower <= y.mean()+1e-12) & (y.mean() <= upper+1e-12)
                    records.append(dict(
                        bank=bank['name'], target=name, scenario='leave_model_out',
                        n=n, population=N, method=method, strata=h,
                        repetitions=repetitions, coverage=float(coverage.mean()),
                        coverage_mc_se=float(np.sqrt(coverage.mean()*(1-coverage.mean())/repetitions)),
                        mean_width=float(width.mean()), width_ratio_to_srs=float(width.mean()/baseline_width.mean()),
                        paired_width_difference=float(difference.mean()),
                        paired_difference_mc_se=float(difference.std(ddof=1)/np.sqrt(repetitions)),
                        width_p10=float(np.quantile(width, .1)), width_p90=float(np.quantile(width, .9)),
                        allocations='|'.join(map(str, counts)),
                        sizes='|'.join(str(len(g)) for g in groups)))
            print(f'Completed {bank["name"]}: {name}', flush=True)
    return records


def summarize(records):
    summaries = []
    keys = sorted({(r['bank'], r['n'], r['method'], r['strata']) for r in records})
    for bank, n, method, h in keys:
        rows = [r for r in records if (r['bank'], r['n'], r['method'], r['strata']) == (bank, n, method, h)]
        summaries.append(dict(bank=bank, n=n, method=method, strata=h, targets=len(rows),
                              mean_width=float(np.mean([r['mean_width'] for r in rows])),
                              median_width_ratio=float(np.median([r['width_ratio_to_srs'] for r in rows])),
                              minimum_width_ratio=min(r['width_ratio_to_srs'] for r in rows),
                              maximum_width_ratio=max(r['width_ratio_to_srs'] for r in rows),
                              targets_narrower_than_srs=sum(r['width_ratio_to_srs'] < 1 for r in rows),
                              mean_coverage=float(np.mean([r['coverage'] for r in rows])),
                              minimum_coverage=min(r['coverage'] for r in rows)))
    return summaries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repetitions', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=20261011)
    parser.add_argument('--budgets', type=int, nargs='+', default=[100])
    parser.add_argument('--output-tag', default='2026-10-11-exact-partitions')
    args = parser.parse_args()
    if args.repetitions < 2 or any(n < 10 or n >= 500 for n in args.budgets):
        raise ValueError('Require at least two repetitions and budgets in [10,499]')
    output = HERE / 'results' / args.output_tag
    if output.exists():
        raise FileExistsError(f'Preserving completed evidence: {output}')
    output.mkdir()
    records = replay([load_normalized_swe(), load_stage_e()], args.repetitions, args.seed, args.budgets)
    write_csv(output/'exact_partitions.csv', records)
    write_csv(output/'summary.csv', summarize(records))
    sources = [Path(__file__), HERE/'replay.py', HERE/'results/swe_v2_outcomes.csv',
               ROOT/'experiments/data-audits/results/marin_delphi_gsm8k_flexible.csv',
               ROOT/'experiments/statistical-audits/exact_binary_audit.py']
    manifest = dict(
        date_local='2026-10-11', date_utc='2026-10-12', seed=args.seed,
        repetitions=args.repetitions, budgets=args.budgets,
        target='fixed saved binary outcome-bank mean; each target model held out from all design choices',
        methods='H=2,3,5 equal-sized historical-score strata; proportional and historical residual Neyman with half proportional floor; exact SRS comparator',
        interval='Invert two hypergeometric tails at alpha/H per stratum; sum count bounds and divide by N',
        guarantee='Coverage at least95% for each prespecified fixed-budget design under uniform-within-stratum sampling; neither simultaneous across reported designs nor optional-stopping coverage',
        pairing='IID random task keys shared across all compared designs/budgets within each target; independent hashed streams across target models',
        confirmation_rule='After n100 screen, independently evaluate n50/200 if H2 gives median width ratio below1 in either bank; do not choose target-specific H or allocation',
        cost='No new downloads, model runs, paid API calls, or cloud work; CPU-only subsampling of existing outcomes',
        sources={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(f'Saved {len(records)} interval cells in {output}')


if __name__ == '__main__':
    main()
