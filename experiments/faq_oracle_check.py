"""Exact finite enumeration probing FAQ v3 Theorem 3.2's oracle setup.

Question: fixed Bernoulli bank labels reused on repeated draws, or fresh labels
per draw? The main PAI unbiasedness result is not being challenged here.
"""
from itertools import product
import json
from pathlib import Path
import numpy as np


def enumerate_policy(adaptive=False, fresh=False):
    p=np.array([.1,.8]);v=p*(1-p);q0=np.sqrt(v);q0/=q0.sum()
    records=[]
    if fresh:
        for i,j,y1,y2 in product(range(2),range(2),range(2),range(2)):
            q=q0.copy()
            if adaptive:
                post=v.copy();post[i]=(y1-p[i])**2
                q=np.sqrt(post);q/=q.sum()
            weight=q0[i]*q[j]*(p[i] if y1 else 1-p[i])*(p[j] if y2 else 1-p[j])
            r1=(y1-p[i])/(2*q0[i]);r2=(y2-p[j])/(2*q[j])
            records.append((weight,p.mean()+(r1+r2)/2,r1,r2))
    else:
        for ys in product(range(2),repeat=2):
            y=np.array(ys);bank_mass=np.prod(np.where(y,p,1-p))
            for i,j in product(range(2),repeat=2):
                q=q0.copy()
                if adaptive:
                    post=v.copy();post[i]=(y[i]-p[i])**2
                    q=np.sqrt(post);q/=q.sum()
                weight=bank_mass*q0[i]*q[j]
                r1=(y[i]-p[i])/(2*q0[i]);r2=(y[j]-p[j])/(2*q[j])
                records.append((weight,p.mean()+(r1+r2)/2,r1,r2))
    a=np.array(records);w=a[:,0];mean=w@a[:,1]
    return {'label_semantics':'fresh per query' if fresh else 'fixed bank, reused on duplicate',
        'policy':'adaptive posterior residual moment' if adaptive else 'constant sqrt(p(1-p))',
        'total_probability':float(w.sum()),'mean_estimate':float(mean),
        'variance_about_theta_star':float(w@((a[:,1]-p.mean())**2)),
        'cross_moment_of_corrections':float(w@(a[:,2]*a[:,3]))}


if __name__=='__main__':
    rows=[enumerate_policy(a,f) for f in [False,True] for a in [False,True]]
    out=Path(__file__).parent/'results';out.mkdir(exist_ok=True)
    (out/'faq_oracle_check.json').write_text(json.dumps({'p':[.1,.8],'N':2,'n_b':2,
        'scope':'exact enumeration; interpretation-sensitive check of oracle policy, not Theorem 3.1',
        'results':rows},indent=2)+'\n')
    for row in rows: print(json.dumps(row))
