"""Noise-free expected width and coverage for the completed joint-LR table.

Reuses the immutable table without modifying/rerunning prior evidence. Target
stratum totals enter only this exhaustive diagnostic evaluation, never designs.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from exact_partition_replay import exact_bounds, load_normalized_swe, partition_history
from joint_exact_replay import hypergeom_table
from replay import HERE, ROOT, write_csv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--table-tag', default='2026-10-11-joint-exact')
    parser.add_argument('--output-tag', default='2026-10-11-joint-exact-expectations')
    args = parser.parse_args()
    output = HERE/'results'/args.output_tag
    if output.exists():
        raise FileExistsError(f'Preserving completed evidence: {output}')
    table_path = HERE/'results'/args.table_tag/'interval_table.csv'
    table_rows = list(csv.DictReader(table_path.open()))
    if len(table_rows) != 2601 or [(int(r['x1']),int(r['x2'])) for r in table_rows] != [(x,y) for x in range(51) for y in range(51)]:
        raise ValueError('Require complete canonical51x51 interval table')
    joint = tuple(np.array([int(r[key]) for r in table_rows]).reshape(51,51)/500
                  for key in ('lower_total','upper_total'))
    all_counts = np.array([(x,y) for x in range(51) for y in range(51)])
    bonferroni = tuple(a.reshape(51,51) for a in exact_bounds(500,[250,250],[50,50],all_counts))
    srs = exact_bounds(500,[500],[100],np.arange(101)[:,None])
    # The second output uses exact integer combinations converted to float,
    # independent of the lgamma calculations used to construct the LR table.
    _, stratum_pmf, _ = hypergeom_table(250,50)
    _, srs_pmf, _ = hypergeom_table(500,100)
    rows = []
    bank = load_normalized_swe()
    for target,name in enumerate(bank['models']):
        history = bank['labels'][:, [i for i in range(len(bank['models'])) if i != target]]
        groups,_ = partition_history(history,2)
        counts = [int(bank['labels'][g,target].sum()) for g in groups]
        truth = sum(counts)/500
        joint_probability = np.outer(stratum_pmf[counts[0]],stratum_pmf[counts[1]])
        uniform_probability = srs_pmf[sum(counts)]
        uniform_width = float(np.sum(uniform_probability*(srs[1]-srs[0])))
        for method,interval,probability in [('uniform',srs,uniform_probability),
                                            ('bonferroni_h2',bonferroni,joint_probability),
                                            ('joint_lr_h2',joint,joint_probability)]:
            lo,hi=interval
            mean_width=float(np.sum(probability*(hi-lo)))
            coverage=float(np.sum(probability*((lo<=truth+1e-12)&(truth<=hi+1e-12))))
            if abs(probability.sum()-1)>1e-12 or coverage<.95-1e-12:
                raise AssertionError((name,method,coverage,probability.sum()))
            rows.append(dict(bank='swe_v2',target=name,n=100,population=500,method=method,
                             diagnostic_true_K1=counts[0],diagnostic_true_K2=counts[1],
                             expected_full_width=mean_width,exact_coverage=coverage,
                             expected_width_ratio_to_srs=mean_width/uniform_width,
                             expected_width_difference_srs=mean_width-uniform_width))
    summary=[]
    for method in ['uniform','bonferroni_h2','joint_lr_h2']:
        selected=[r for r in rows if r['method']==method]
        summary.append(dict(method=method,targets=len(selected),
                            mean_expected_full_width=float(np.mean([r['expected_full_width'] for r in selected])),
                            median_expected_width_ratio=float(np.median([r['expected_width_ratio_to_srs'] for r in selected])),
                            minimum_expected_width_ratio=min(r['expected_width_ratio_to_srs'] for r in selected),
                            maximum_expected_width_ratio=max(r['expected_width_ratio_to_srs'] for r in selected),
                            targets_narrower_than_srs=sum(r['expected_width_ratio_to_srs']<1 for r in selected),
                            mean_exact_coverage=float(np.mean([r['exact_coverage'] for r in selected])),
                            minimum_exact_coverage=min(r['exact_coverage'] for r in selected)))
    output.mkdir()
    write_csv(output/'exact-expectations.csv',rows)
    write_csv(output/'summary.csv',summary)
    sources=[Path(__file__),HERE/'joint_exact_replay.py',HERE/'exact_partition_replay.py',HERE/'replay.py',
             table_path,table_path.parent/'validation.json',HERE/'results/swe_v2_outcomes.csv',
             ROOT/'experiments/statistical-audits/exact_binary_audit.py']
    manifest=dict(date_local='2026-10-11',date_utc='2026-10-12',
                  evaluation='Exact sums over every possible joint count or SRS count under each fixed target bank; integer-combination PMFs converted to float',
                  target_totals='Used only to evaluate prespecified procedures; never for strata, sampling, intervaltable, or method tuning',
                  randomization='None: this supplement analytically evaluates the prior paired Monte Carlo designs',
                  expected_cost='Both SRS100of500 and50of250perstratum include each task with probability0.2; equal expected saved label and historical dollar costs, not equal realized costs',
                  guarantee='Same per-design fixed-budget finite binary bank guarantee as completed table; no optional stopping or simultaneous model comparison',
                  sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
