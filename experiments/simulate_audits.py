"""Reproducible falsification experiments; all data here are SYNTHETIC."""
from pathlib import Path
import csv
import json
import math
import numpy as np
from randomized_audit import audit_estimate, optimal_probabilities
from exact_binary_audit import stratified_interval, hypergeometric_interval

OUT=Path(__file__).resolve().parent/'results'
SEED=20261005
REPEATS=10000


def coverage(lo, hi, truth):
    return float(np.mean((lo <= truth) & (truth <= hi)))


def run():
    OUT.mkdir(exist_ok=True)
    rng=np.random.default_rng(SEED)
    rows=[]
    for n in [89,500]:
        for scenario in ['informative','uninformative','shifted_overconfident','rare_success']:
            group=rng.random(n)<0.5
            if scenario=='informative':
                true_prob=np.where(group,0.98,0.02)
                prediction=true_prob.copy()
            elif scenario=='uninformative':
                true_prob=np.full(n,0.5)
                prediction=true_prob.copy()
            elif scenario=='shifted_overconfident':
                true_prob=np.where(group,0.35,0.02)
                prediction=np.where(group,0.98,0.02)
            else:
                true_prob=np.full(n,0.02)
                prediction=np.full(n,0.001)
            y=(rng.random(n)<true_prob).astype(float)
            truth=y.mean()
            prob=np.full(n,0.25)
            prefix_fraction=0.10
            total_fraction=prefix_fraction+(1-prefix_fraction)*prob.mean()
            mask=rng.random((REPEATS,n))<prob
            observed=np.where(mask,y,np.nan)
            result=audit_estimate(prediction,prob,observed)
            actual_variance=float(np.sum((1/prob-1)*(y-prediction)**2)/n**2)
            # Equal EXPECTED cost baseline. Sample without replacement; all
            # tasks in this experiment have full cost one.
            m=max(2,min(n,int(np.floor(n*total_fraction))))
            inds=np.argpartition(rng.random((REPEATS,n)),m-1,axis=1)[:,:m]
            sample=y[inds]
            uniform_est=sample.mean(axis=1)
            uniform_var=(1-m/n)*sample.var(axis=1,ddof=1)/m
            uniform_radius=1.959963984540054*np.sqrt(uniform_var)
            naive=np.where(mask,y,prediction).mean(axis=1)
            exact_lo,exact_hi=stratified_interval(prediction > 0.5, observed)
            uniform_bounds=np.array([hypergeometric_interval(n,m,int(k))
                                     for k in sample.sum(axis=1)])/n
            for method,est,lo,hi in [
                ('randomized_audit_normal',result.estimate,result.normal_lower,result.normal_upper),
                ('randomized_audit_hoeffding',result.estimate,result.hoeffding_lower,result.hoeffding_upper),
                ('randomized_audit_exact_stratified',result.estimate,exact_lo,exact_hi),
                ('uniform_full_runs_normal',uniform_est,uniform_est-uniform_radius,uniform_est+uniform_radius),
                ('uniform_full_runs_exact',uniform_est,uniform_bounds[:,0],uniform_bounds[:,1]),
                ('prediction_replacement_no_CI',naive,None,None),
            ]:
                row={'scenario':scenario,'bank_size':n,'method':method,
                    'truth':float(truth),'expected_cost_fraction':float(m/n if method.startswith('uniform_full_runs') else total_fraction),
                    'bias':float(np.mean(est-truth)), 'rmse':float(np.sqrt(np.mean((est-truth)**2))),
                    'coverage':None if lo is None else coverage(lo,hi,truth),
                    'mean_interval_width':None if lo is None else float(np.mean(hi-lo)),
                    'exact_audit_sd':math.sqrt(actual_variance)}
                rows.append(row)
    # Auditing requires predictive signal early enough to repay the prefix.
    # IID target, constant continuation pi, calibrated prefix prediction:
    # efficiency ratio = [r+(1-r)pi] [1+(1/pi-1)kappa].
    # kappa = E Var(Y|prefix) / Var(Y). Smaller is more informative.
    frontiers=[]
    for r in [0.05,0.10,0.25,0.50]:
        for kappa in [0.05,0.10,0.25,0.50,0.75,1.0]:
            grid=np.linspace(0.05,1,1000)
            ratio=(r+(1-r)*grid)*(1+(1/grid-1)*kappa)
            best=int(np.argmin(ratio))
            frontiers.append({'prefix_cost_fraction':r,'residual_variance_fraction':kappa,
                'best_continuation_probability':float(grid[best]),
                'best_asymptotic_cost_variance_ratio':float(ratio[best])})
    for name,records in [('synthetic_audits',rows),('break_even',frontiers)]:
        with (OUT/(name+'.csv')).open('w') as f:
            writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    (OUT/'simulation_manifest.json').write_text(json.dumps({'seed':SEED,'repetitions':REPEATS,
        'numpy_version':np.__version__,'data':'synthetic; one fixed full-outcome bank per scenario',
        'target':'finite realized bank mean; randomness in evaluation audit/sample selection',
        'interval_scope':'fixed design, fixed horizon; normal is approximate; Hoeffding is conservative',
        'cost':'normalized assumed equal full-run costs; baseline uses at most audit expected cost',
        'not_established':['real-trace efficiency','online Harbor savings','anytime validity','generalization across task populations']},indent=2)+'\n')
    for row in rows:
        if row['bank_size']==500:
            print(row['scenario'],row['method'],'bias',round(row['bias'],4),
                  'rmse',round(row['rmse'],4),'coverage',row['coverage'])


if __name__=='__main__':
    run()
