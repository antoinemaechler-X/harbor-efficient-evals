"""Honest target-specific power tuning with all pilot labels charged to budget.

Unlike same-sample plug-in tuning, the estimator accounts for the pilot's known
sum exactly and estimates only the remaining population after freezing lambda.
The unconditional variance is evaluated by Monte Carlo, not claimed analytic.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from replay import HERE, ROOT, historical_design, load_stage_e, load_swe, scenario_history, write_csv


def pilot_estimate(y, f, permutations, pilot_count, total_count):
    population = len(y)
    if not 2 <= pilot_count <= total_count-2 <= population-2:
        raise ValueError('Need at least two pilot and two audit observations')
    pilot = permutations[:, :pilot_count]
    audit = permutations[:, pilot_count:total_count]
    yp, fp = y[pilot], f[pilot]
    yc, fc = yp-yp.mean(axis=1,keepdims=True), fp-fp.mean(axis=1,keepdims=True)
    denominator = np.sum(fc**2,axis=1)
    lam = np.clip(np.divide(np.sum(fc*yc,axis=1),denominator,
                            out=np.zeros(len(pilot)),where=denominator>0),0,1)
    remaining_count = population-pilot_count
    remaining_f_mean = (f.sum()-fp.sum(axis=1))/remaining_count
    residual = y[audit]-lam[:,None]*f[audit]
    remaining_weight = remaining_count/population
    estimate = yp.sum(axis=1)/population + remaining_weight*(lam*remaining_f_mean+residual.mean(axis=1))
    audit_count = total_count-pilot_count
    variance = remaining_weight**2 * (1-audit_count/remaining_count) * residual.var(axis=1,ddof=1)/audit_count
    return estimate, variance, lam


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repetitions',type=int,default=2000)
    parser.add_argument('--seed',type=int,default=20261011)
    parser.add_argument('--output-tag',default='2026-10-11-pilot-power')
    args=parser.parse_args()
    output=HERE/'results'/args.output_tag
    if output.exists():
        raise FileExistsError(f'Preserving completed evidence: {output}')
    output.mkdir()
    rows=[]
    for bank in [load_swe(),load_stage_e()]:
        for target,model in enumerate(bank['models']):
            scenario='leave_model_out'
            history=bank['labels'][:,scenario_history(bank,target,scenario)]
            f,historical_lambda,_,_=historical_design(history)
            y=bank['labels'][:,target]
            n=100
            key=f"{args.seed}|{bank['name']}|{scenario}|{model}".encode()
            rng=np.random.default_rng(int.from_bytes(hashlib.sha256(key).digest()[:8],'little'))
            permutations=np.argsort(rng.random((args.repetitions,len(y))),axis=1)
            oracle_variance=(1-n/len(y))*np.var(y-historical_lambda*f,ddof=1)/n
            for m in [10,20,40]:
                estimate,variance,lam=pilot_estimate(y,f,permutations,m,n)
                errors=estimate-y.mean()
                halfwidth=1.959963984540054*np.sqrt(variance)
                rows.append(dict(bank=bank['name'],target=model,population=len(y),total_count=n,
                                 pilot_count=m,audit_count=n-m,repetitions=args.repetitions,
                                 mean_error=errors.mean(),rmse=np.sqrt(np.mean(errors**2)),
                                 mse_ratio_to_frozen_historical_exact_variance=np.mean(errors**2)/oracle_variance,
                                 normal_coverage=np.mean(np.abs(errors)<=halfwidth+1e-12),
                                 mean_normal_halfwidth=halfwidth.mean(),
                                 mean_pilot_lambda=lam.mean(),historical_lambda=historical_lambda,
                                 expected_cost=bank['costs'][:,target].sum()*n/len(y),cost_unit=bank['unit']))
    write_csv(output/'pilot_power.csv',rows)
    manifest=dict(seed=args.seed,repetitions=args.repetitions,date_local='2026-10-11',
                  estimand='Fixed stored outcome-bank mean; exactly account for known pilot sum and correct remaining bank with independently audited residuals.',
                  guarantee='Design unbiased conditional on the pilot; normal intervals remain approximate. Total budget includes all pilot labels.',
                  variance_note='Ratios use empirical MSE for pilot methods vs exact frozen-method design variance, not exact pilot-method variance.',
                  sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),HERE/'replay.py']})
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'Completed {len(rows)} pilot-power cells')


if __name__=='__main__':
    main()
