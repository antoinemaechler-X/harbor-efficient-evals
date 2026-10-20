"""Exact binary confidence intervals on real-label fixed-budget SWE replays.

Reuses the repository's independently tested hypergeometric inversion. This is
an exact stratified binary baseline, not a prediction-powered interval. Keeps
its results separate from the normal/Serfling control-variate comparison.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from replay import HERE, ROOT, allocate, historical_design, load_swe, scenario_history, write_csv

sys.path.insert(0, str(ROOT / "experiments/statistical-audits"))
from exact_binary_audit import hypergeometric_interval


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repetitions', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=20261011)
    parser.add_argument('--output-tag', default='2026-10-11-exact')
    args = parser.parse_args()
    output = HERE / 'results' / args.output_tag
    if output.exists():
        raise FileExistsError(f'Preserving completed evidence: {output}')
    output.mkdir()
    bank = load_swe()
    results = []
    for scenario in ['leave_model_out', 'leave_provider_out']:
        for target, model in enumerate(bank['models']):
            history = bank['labels'][:, scenario_history(bank, target, scenario)]
            _, _, strata, proxy = historical_design(history)
            y = bank['labels'][:, target]
            key = f"{args.seed}|{bank['name']}|{scenario}|{model}".encode()
            rng = np.random.default_rng(int.from_bytes(hashlib.sha256(key).digest()[:8], 'little'))
            uniform = [np.argsort(rng.random((args.repetitions, len(y))), axis=1)]
            stratified = [np.argsort(rng.random((args.repetitions, len(group))), axis=1) for group in strata]
            for n in [20, 50, 100, 200, 400, len(y)]:
                designs = [('uniform', [np.arange(len(y))], [n], uniform),
                           ('stratified', strata, allocate([len(g) for g in strata], n), stratified),
                           ('stratified_neyman_guarded', strata, allocate([len(g) for g in strata], n, proxy, .5), stratified)]
                for method, groups, counts, permutations in designs:
                    lower, upper = np.zeros(args.repetitions), np.zeros(args.repetitions)
                    for group, count, perm in zip(groups, counts, permutations):
                        successes = y[group[perm[:, :count]]].sum(axis=1).astype(int)
                        # Cached lookup: intervals depend only on N,n,k,alpha.
                        intervals = {int(k):hypergeometric_interval(len(group), int(count), int(k), .05/len(groups)) for k in np.unique(successes)}
                        lower += np.array([intervals[int(k)][0] for k in successes]) / len(y)
                        upper += np.array([intervals[int(k)][1] for k in successes]) / len(y)
                    coverage = np.mean((lower <= y.mean()+1e-12) & (y.mean() <= upper+1e-12))
                    results.append(dict(bank=bank['name'], scenario=scenario, target=model, n=n,
                                        population=len(y), repetitions=args.repetitions, method=method,
                                        coverage=coverage, mean_width=np.mean(upper-lower),
                                        width_p10=np.quantile(upper-lower,.1), width_p90=np.quantile(upper-lower,.9),
                                        allocations='|'.join(map(str,counts))))
    write_csv(output / 'exact_intervals.csv', results)
    manifest = dict(seed=args.seed, repetitions=args.repetitions, date_local='2026-10-11',
                    method='Hypergeometric two-tail inversion, Bonferroni across fixed historical strata',
                    guarantee='Fixed-budget coverage at least95% under stated uniform-within-stratum finite-bank design; no stopping guarantee',
                    sources={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in [
                        Path(__file__), HERE/'results/swe_v2_outcomes.csv',
                        ROOT/'experiments/statistical-audits/exact_binary_audit.py']})
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'Completed {len(results)} exact interval cells')


if __name__ == '__main__':
    main()
