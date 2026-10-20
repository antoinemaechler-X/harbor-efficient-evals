"""Paper-style diagnostic figures from the locked batch-10 replay, no reruns.

Requires NumPy and Matplotlib. Figure bands represent randomization Monte Carlo
standard errors conditional on the five fixed targets, not population uncertainty.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = {
    'uniform_with_replacement':'Uniform draws',
    'frozen_prediction_uniform':'Frozen prediction',
    'faq_sequential':'Sequential FAQ',
    'faq_batch10_scheduled':'Batch-10 FAQ',
    'faq_preplanned_initial':'Fully preplanned',
    'faq_preplanned_scheduled':'Preplanned + schedule',
    'faq_batch10_warm10':'Batch 10 + uniform start',
    'faq_batch10_cov4':'Batch 10 + broader prior',
}
COLORS = dict(zip(NAMES, ['#83909c','#8366ac','#306cc0','#07877e','#d69b25','#c86546','#bd5f96','#283e67']))
TARGET_NAMES = ['AutoCodeRover','Amazon Q','SWE-agent 1.0','Rovo Dev','Sonar']
MAIN = list(NAMES)[:5]
COLD = ['faq_batch10_scheduled','faq_batch10_warm10','faq_batch10_cov4']


def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':11,
        'axes.labelsize':9,'axes.spines.top':False,'axes.spines.right':False,
        'axes.edgecolor':'#bbc4cd','axes.labelcolor':'#283444','text.color':'#283444',
        'xtick.color':'#536170','ytick.color':'#536170','grid.color':'#e7ebee',
        'axes.grid':True,'grid.linewidth':.6,'legend.frameon':False,
        'savefig.facecolor':'white','svg.fonttype':'none'})


def mean_se(x):
    return float(np.mean(x)), float(np.std(x,ddof=1)/np.sqrt(len(x)))


def macro_rmse(errors):
    """Mean target RMSE, same aggregation as earlier reports; delta-method MCSE."""
    mse=np.mean(errors**2,axis=1)
    rmse=np.sqrt(mse)
    influence=np.mean((errors**2-mse[:,None])/(2*np.maximum(rmse[:,None],1e-30)),axis=0)
    return float(rmse.mean()),float(influence.std(ddof=1)/np.sqrt(errors.shape[1]))


def load(directory):
    protocol=json.loads((directory/'planned_manifest.json').read_text())
    completion=json.loads((directory/'completion.json').read_text())
    if completion['status']!='complete':raise ValueError('Only completed evidence can be plotted')
    for name,h in completion['output_hashes'].items():
        if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=h:
            raise ValueError('Changed evidence: '+name)
    datasets={}
    for B in protocol['config']['budgets']:
        by_target=[]
        for t,name in enumerate(protocol['targets']):
            with np.load(directory/f'replicates-target{t:02d}-B{B}.npz',allow_pickle=False) as saved:
                d={k:saved[k].copy() for k in saved.files}
            if d['target'].item()!=name or d['methods'].tolist()!=protocol['config']['methods']:
                raise ValueError('Target or policy mismatch')
            by_target.append(d)
        datasets[B]=by_target
    return protocol,datasets


def matrix(datasets,B,method,key):
    return np.stack([d[key][d['methods'].tolist().index(method)] for d in datasets[B]])


def plot_line(ax,x,means,ses,method,scale=1):
    means,ses=np.asarray(means)*scale,np.asarray(ses)*scale
    ax.plot(x,means,'o-',ms=4,lw=1.8,label=NAMES[method],color=COLORS[method])
    ax.fill_between(x,means-ses,means+ses,alpha=.12,color=COLORS[method],linewidth=0)


def finish(fig,output,name):
    fig.savefig(output/f'{name}.png',dpi=230,bbox_inches='tight')
    fig.savefig(output/f'{name}.svg',bbox_inches='tight')
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,default=HERE/'results/2026-10-12-batch10-study')
    parser.add_argument('--output',type=Path,default=HERE/'figures/2026-10-12-batch10')
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError('Use fresh figure directory')
    protocol,data=load(args.input)
    args.output.mkdir(parents=True)
    style()
    budgets=sorted(data)
    methods=protocol['config']['methods']
    truth=np.array([d['truth'].item() for d in data[budgets[0]]])
    stats=[]
    for B in budgets:
        uniform_width=matrix(data,B,'uniform_with_replacement','eq9_halfwidth').mean(axis=0)*2
        for method in methods:
            errors=matrix(data,B,method,'error')
            rmse,rmse_se=macro_rmse(errors)
            row=dict(budget=B,method=method,mean_target_rmse_pp=100*rmse,rmse_mc_se_pp=100*rmse_se,
                     pooled_rmse_pp=100*float(np.sqrt(np.mean(errors**2))))
            for kind in ['eq9','increment','robust']:
                lo,hi=matrix(data,B,method,kind+'_lower'),matrix(data,B,method,kind+'_upper')
                coverage=((lo<=truth[:,None])&(truth[:,None]<=hi)).mean(axis=0)
                width=np.maximum(hi-lo,0).mean(axis=0)
                row[kind+'_coverage'],row[kind+'_coverage_mc_se']=mean_se(coverage)
                row[kind+'_width_pp'],row[kind+'_width_mc_se_pp']=[100*v for v in mean_se(width)]
            width=matrix(data,B,method,'eq9_halfwidth').mean(axis=0)*2
            if np.any(width<=0):raise ValueError('Nonpositive mean width; ESS needs explicit missingness handling')
            row['width_ess_proxy'],row['width_ess_mc_se']=mean_se((uniform_width/width)**2)
            row['mean_distinct_labels'],row['distinct_labels_mc_se']=mean_se(matrix(data,B,method,'distinct_labels').mean(axis=0))
            row['eq9_negative_fraction']=float((matrix(data,B,method,'eq9_variance_raw')<0).mean())
            stats.append(row)
    lookup={(r['budget'],r['method']):r for r in stats}

    def values(method,key):return [lookup[B,method][key] for B in budgets]

    fig,ax=plt.subplots(figsize=(7,3.45),layout='constrained')
    for method in MAIN:
        plot_line(ax,budgets,values(method,'mean_target_rmse_pp'),values(method,'rmse_mc_se_pp'),method)
    N=protocol['population']
    srs=[100*np.mean(np.sqrt((1-B/N)*N/(N-1)*truth*(1-truth)/B)) for B in budgets]
    ax.plot(budgets,srs,'--',color='#3f454c',lw=1.25,label='Uniform without replacement (exact)')
    ax.set(xlabel='Assigned draws (fixed budget)',ylabel='Mean target RMSE (percentage points)',title='Accuracy with delayed feedback')
    ax.legend(ncol=2,fontsize=8,loc='upper right')
    finish(fig,args.output,'accuracy_curves')

    fig,axes=plt.subplots(1,2,figsize=(7,3.05),layout='constrained')
    for method in ['faq_sequential','faq_batch10_scheduled','faq_preplanned_initial']:
        plot_line(axes[0],budgets,values(method,'width_ess_proxy'),values(method,'width_ess_mc_se'),method)
        plot_line(axes[1],budgets,values(method,'eq9_coverage'),values(method,'eq9_coverage_mc_se'),method,100)
    axes[0].axhline(1,color='#83909c',ls=':',lw=1)
    axes[0].set(title='Paper-style width efficiency',ylabel='Squared CI-width ratio vs uniform',xlabel='Assigned draws')
    axes[1].axhline(95,color='#83909c',ls='--',lw=1)
    axes[1].set(title='Coverage of the same intervals',ylabel='Eq. 9 normal coverage (%)',xlabel='Assigned draws',ylim=(65,101))
    axes[0].legend(fontsize=8)
    finish(fig,args.output,'paper_style_efficiency')

    fig,axes=plt.subplots(1,2,figsize=(7,3.05),layout='constrained')
    for method in COLD:
        plot_line(axes[0],budgets,values(method,'mean_target_rmse_pp'),values(method,'rmse_mc_se_pp'),method)
    axes[0].set(title='Initialization: identical budget',xlabel='Assigned draws',ylabel='Mean target RMSE (points)')
    axes[0].legend(fontsize=7.6)
    B=max(budgets);reference=matrix(data,B,COLD[0],'error')**2
    paired=[]
    for offset,method in [(-.1,COLD[1]),(.1,COLD[2])]:
        delta=matrix(data,B,method,'error')**2-reference
        means=delta.mean(axis=1)*10000
        ses=delta.std(axis=1,ddof=1)/np.sqrt(delta.shape[1])*10000
        axes[1].errorbar(means,np.arange(len(truth))+offset,xerr=1.96*ses,fmt='o',ms=4,color=COLORS[method],capsize=2)
        for i,(mean,se) in enumerate(zip(means,ses)):
            paired.append(dict(target=protocol['targets'][i],method=method,reference=COLD[0],budget=B,
                               paired_mse_difference_pp_squared=float(mean),paired_mse_difference_mc_se_pp_squared=float(se)))
    axes[1].axvline(0,color='#83909c',ls='--',lw=1)
    axes[1].set(yticks=np.arange(5),yticklabels=TARGET_NAMES,xlabel='MSE change vs batch 10 (points squared)',title=f'Paired target effects at {B} draws')
    axes[1].invert_yaxis()
    finish(fig,args.output,'cold_start')

    fig,axes=plt.subplots(1,2,figsize=(7,3.0),layout='constrained')
    for kind,label,color in [('eq9','Eq. 9 normal','#d69b25'),('increment','Increment normal','#07877e'),('robust','Finite-sample bound','#283e67')]:
        method='faq_batch10_scheduled'
        axes[0].plot(budgets,values(method,kind+'_width_pp'),'o-',color=color,label=label)
        axes[1].plot(budgets,100*np.array(values(method,kind+'_coverage')),'o-',color=color,label=label)
    axes[0].set(title='Batch 10: honest width comparison',xlabel='Assigned draws',ylabel='Mean full interval width (points)',yscale='log')
    axes[0].legend(fontsize=8)
    axes[1].axhline(95,color='#83909c',ls='--',lw=1)
    axes[1].set(title='Batch 10: observed coverage',xlabel='Assigned draws',ylabel='Coverage (%)',ylim=(65,101))
    finish(fig,args.output,'confidence_tradeoff')

    fig,axes=plt.subplots(1,2,figsize=(7,3.0),layout='constrained')
    for method in ['uniform_with_replacement','faq_sequential','faq_batch10_scheduled','faq_preplanned_initial']:
        axes[0].plot(budgets,values(method,'mean_distinct_labels'),'o-',ms=4,color=COLORS[method],label=NAMES[method])
    axes[0].plot(budgets,budgets,':',lw=1,color='#83909c',label='One new task per draw')
    axes[0].set(title='Draws and distinct recorded tasks',xlabel='Assigned draws',ylabel='Mean distinct labels')
    axes[0].legend(fontsize=7.8)
    old=json.loads((HERE/'results/2026-10-11-submission-score/summary.json').read_text())['faq']
    for method in ['uniform_with_replacement','faq_sequential']:
        for bank,linestyle in [('full','-'),('random_500','--')]:
            rows=sorted([r for r in old if r['method']==method and r['bank']==bank],key=lambda r:int(r['draws']))
            axes[1].plot([int(r['draws']) for r in rows],[r['mean_rmse_pp'] for r in rows],marker='o',ls=linestyle,color=COLORS[method],label=NAMES[method]+(' / 2,294' if bank=='full' else ' / 500'))
    axes[1].set(title='Earlier matched bank-size check',xlabel='Assigned draws',ylabel='Mean target RMSE (points)')
    axes[1].legend(fontsize=7.5)
    finish(fig,args.output,'accounting_and_size')

    fig,axes=plt.subplots(2,3,figsize=(7,4.8),sharex=True,sharey=True,layout='constrained')
    for j,ax in enumerate(axes.flat):
        if j==5:
            ax.axis('off')
            handles,labels=axes.flat[0].get_legend_handles_labels()
            ax.legend(handles,labels,loc='center',fontsize=9)
            continue
        for method in MAIN:
            y=[100*np.sqrt(np.mean(matrix(data,B,method,'error')[j]**2)) for B in budgets]
            ax.plot(budgets,y,'o-',ms=3,lw=1.5,color=COLORS[method],label=NAMES[method])
        ax.set_title(TARGET_NAMES[j]+' | score '+f'{100*truth[j]:.1f}%')
        if j>=3:ax.set_xlabel('Assigned draws')
        if j%3==0:ax.set_ylabel('RMSE (points)')
    finish(fig,args.output,'per_target_curves')

    fig,ax=plt.subplots(figsize=(7,1.4),layout='constrained')
    ax.axis('off')
    ax.text(.5,.71,r'$\phi_t=\overline{m}_t+\frac{y_{I_t}-m_{t,I_t}}{Nq_{t,I_t}},\qquad\widehat{\theta}_B=\frac{1}{B}\sum_{t=1}^{B}\phi_t$',ha='center',va='center',fontsize=19)
    ax.text(.5,.19,r'$\mathrm{E}[\phi_t\mid\mathrm{past}]=\theta,\qquad\widehat{V}=\frac{\sum_t(\phi_t-\widehat{\theta}_B)^2}{B(B-1)}$',ha='center',va='center',fontsize=17)
    finish(fig,args.output,'estimator_equations')
    fig,ax=plt.subplots(figsize=(7,1.2),layout='constrained');ax.axis('off')
    ax.text(.5,.5,r'$r_B=\frac{\log(2/\alpha)}{\lambda B}+\frac{\lambda}{8B}\sum_{t=1}^{B}L_t^2,\qquad\lambda=\sqrt{\frac{8\log(2/\alpha)}{4B}}$',ha='center',va='center',fontsize=19)
    finish(fig,args.output,'bound_equation')
    with (args.output/'plot_metrics.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(stats[0]));writer.writeheader();writer.writerows(stats)
    summary=dict(metrics=stats,paired_cold_start=paired,uniform_srs_exact_rmse_pp=dict(zip(map(str,budgets),srs)),
                 metric_conventions={'rmse':'Mean of five target-specific RMSEs, retaining earlier report convention; delta-method MC SE.',
                    'ess':'Within each replicate average target Eq9 fullwidths, square uniform/method ratio, then mean +/-1 SE across repetitions.',
                    'coverage':'Within each repetition mean five target coverages, then mean +/-1 SE.',
                    'intervals':'Normal Eq9/increment endpoints unclipped; finite-sample bound intersects [0,1].',
                    'paired_cold':'Per-target MSE difference vs batch10, 95% Monte Carlo bars; no multiplicity-adjusted claim.'})
    (args.output/'plot_metrics.json').write_text(json.dumps(summary,indent=2)+'\n')
    manifest=dict(numpy=np.__version__,matplotlib=matplotlib.__version__,protocol_sha256=hashlib.sha256((args.input/'planned_manifest.json').read_bytes()).hexdigest(),
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.output.iterdir()})
    (args.output/'figure_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'figures':8,'metric_rows':len(stats),'output':str(args.output)},indent=2))


if __name__=='__main__':main()
