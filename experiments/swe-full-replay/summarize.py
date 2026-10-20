"""Summarize saved replay metrics without rerunning evaluations or simulations."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import statistics


def read(path):
    if not path.exists():
        return []
    with path.open() as stream:
        return list(csv.DictReader(stream))


def summarize(directory):
    groups = defaultdict(list)
    for row in read(directory/'exact_variances.csv'):
        if row['labels'] == '100':
            groups[(row['cohort'], row['scenario'], row['bank'], row['method'])].append(row)
    exact = []
    for key, rows in groups.items():
        exact.append(dict(zip(['cohort', 'scenario', 'bank', 'method'], key)) |
                     dict(targets=len({r['target'] for r in rows}), rows=len(rows),
                          mean_exact_rmse_pp=100*statistics.mean(float(r['exact_rmse']) for r in rows),
                          mean_exact_variance=statistics.mean(float(r['exact_variance']) for r in rows),
                          median_variance_ratio=statistics.median(float(r['variance_ratio_to_uniform']) for r in rows)))
    matched = []
    index = {(r['cohort'], r['scenario'], r['bank'], r['method']):r for r in exact}
    for key, row in index.items():
        if key[2] == 'full':
            sub = index[(key[0], key[1], 'random_500', key[3])]
            matched.append(dict(cohort=key[0], scenario=key[1], method=key[3],
                                random500_to_full_mean_variance_ratio=sub['mean_exact_variance']/row['mean_exact_variance']))
    groups = defaultdict(list)
    for row in read(directory/'faq_metrics.csv'):
        groups[(row['cohort'], row['bank'], row['draws'], row['method'])].append(row)
    faq = []
    for key, rows in groups.items():
        faq.append(dict(zip(['cohort', 'bank', 'draws', 'method'], key)) |
                   dict(targets=len(rows), mean_rmse_pp=100*statistics.mean(float(r['rmse']) for r in rows),
                        mean_mse=statistics.mean(float(r['mse']) for r in rows),
                        mean_normal_coverage=statistics.mean(float(r['normal_increment_coverage']) for r in rows),
                        min_normal_coverage=min(float(r['normal_increment_coverage']) for r in rows),
                        mean_distinct_labels=statistics.mean(float(r['mean_distinct_labels']) for r in rows)))
    return dict(exact_at100=exact, matched_size_at100=matched, faq=faq,
                note='Equal weight per target and subbank; selected targets are correlated submissions, not independent model replicates.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    output = args.directory/'summary.json'
    if output.exists():
        raise FileExistsError('Preserve completed summaries')
    result = summarize(args.directory)
    output.write_text(json.dumps(result, indent=2)+'\n')
    for row in result['exact_at100']:
        if row['cohort'] == 'declared_single_attempt' and row['bank'] == 'full':
            print(json.dumps(row))
    for row in result['faq']:
        print(json.dumps(row))
