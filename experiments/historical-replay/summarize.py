"""Summarize a completed replay without rewriting its underlying evidence."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np

from replay import write_csv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path(__file__).resolve().parent / "results/2026-10-11-guarded")
    args = parser.parse_args()
    with (args.input / "replay.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    summaries = []
    groups = sorted({(r['bank'], r['scenario'], int(r['n']), r['method']) for r in rows})
    for bank, scenario, n, method in groups:
        selected = [r for r in rows if (r['bank'],r['scenario'],int(r['n']),r['method']) == (bank,scenario,n,method)]
        values = lambda key: np.array([float(row[key]) for row in selected])
        summaries.append(dict(bank=bank, scenario=scenario, n=n, method=method, targets=len(selected),
                              median_exact_variance_ratio=np.median(values('variance_ratio_to_uniform')),
                              min_exact_variance_ratio=min(values('variance_ratio_to_uniform')),
                              max_exact_variance_ratio=max(values('variance_ratio_to_uniform')),
                              mean_normal_coverage=np.mean(values('normal_coverage')),
                              min_normal_coverage=min(values('normal_coverage')),
                              min_serfling_coverage=min(values('serfling_coverage')),
                              mean_exact_rmse=np.mean(values('exact_rmse')),
                              mean_normal_halfwidth=np.mean(values('normal_mean_halfwidth')),
                              mean_serfling_halfwidth=np.mean(values('serfling_halfwidth')),
                              mean_expected_cost_fraction=np.mean(values('expected_cost_fraction'))))
    write_csv(args.input / 'method_summary.csv', summaries)
    equivalences = []
    for row in rows:
        if row['method'] != 'difference_power' or int(row['n']) == int(row['population']):
            continue
        n, population = int(row['n']), int(row['population'])
        ratio = float(row['variance_ratio_to_uniform'])
        # Solve r*(1/m-1/N) = 1/n-1/N. Full target variance is used
        # POST HOC for this diagnostic, never to choose a deployed sample size.
        equivalent = math.ceil(population * ratio * n / (population-n+ratio*n))
        equivalences.append(dict(bank=row['bank'], scenario=row['scenario'], target=row['target'],
                                 uniform_count=n, equivalent_difference_count=equivalent,
                                 expected_count_reduction=1-equivalent/n,
                                 baseline_expected_cost=float(row['full_cost'])*n/population,
                                 equivalent_expected_cost=float(row['full_cost'])*equivalent/population,
                                 cost_unit=row['cost_unit'],
                                 interpretation='Post-hoc fixed-bank exact-variance equivalence; not CI-width or live savings guarantee'))
    write_csv(args.input / 'variance_equivalent_counts.csv', equivalences)
    print(f"Wrote {len(summaries)} summaries and {len(equivalences)} post-hoc equivalences")


if __name__ == '__main__':
    main()
