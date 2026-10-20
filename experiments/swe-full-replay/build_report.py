"""Build the dated research PDF from completed, frozen replay evidence.

Use the bundled ReportLab/Pillow runtime plus the isolated Matplotlib plotting
dependencies. This does not execute evaluations. Figures are generated separately.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
INK=colors.HexColor('#233247')
TEAL=colors.HexColor('#087f78')
GRAY=colors.HexColor('#5b6877')
PALE=colors.HexColor('#eef5f5')
WIDTH=A4[0]-92


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,default=HERE/'results/2026-10-12-batch10-study')
    parser.add_argument('--figures',type=Path,default=HERE/'figures/2026-10-12-batch10')
    parser.add_argument('--output',type=Path,default=ROOT/'output/pdf/batch-faq-agentic-evaluation-report.pdf')
    args=parser.parse_args()
    protocol=json.loads((args.input/'planned_manifest.json').read_text())
    completion=json.loads((args.input/'completion.json').read_text())
    if completion['status']!='complete':raise ValueError('Report requires completed results')
    metrics=json.loads((args.figures/'plot_metrics.json').read_text())
    lookup={(r['budget'],r['method']):r for r in metrics['metrics']}
    raw=list(csv.DictReader((args.input/'metrics.csv').open()))
    conditions=json.loads((HERE/'results/conditions.json').read_text())
    by_name={r['condition']:r for r in conditions}
    fontdir=Path(matplotlib.get_data_path())/'fonts/ttf'
    for name,file in [('D','DejaVuSans.ttf'),('DB','DejaVuSans-Bold.ttf'),('DI','DejaVuSans-Oblique.ttf'),('DM','DejaVuSansMono.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(fontdir/file)))
    pdfmetrics.registerFontFamily('D',normal='D',bold='DB',italic='DI',boldItalic='DB')
    styles={
        'title':ParagraphStyle('title',fontName='DB',fontSize=28,leading=33,textColor=INK,spaceAfter=14),
        'h1':ParagraphStyle('h1',fontName='DB',fontSize=20,leading=25,textColor=INK,spaceAfter=12),
        'h2':ParagraphStyle('h2',fontName='DB',fontSize=12,leading=17,textColor=TEAL,spaceBefore=10,spaceAfter=5),
        'body':ParagraphStyle('body',fontName='D',fontSize=9.6,leading=14.1,textColor=INK,spaceAfter=8),
        'small':ParagraphStyle('small',fontName='D',fontSize=8.1,leading=11.5,textColor=GRAY,spaceAfter=7),
        'table':ParagraphStyle('table',fontName='D',fontSize=8.5,leading=11.5,textColor=INK),
        'th':ParagraphStyle('th',fontName='DB',fontSize=8.5,leading=11.5,textColor=colors.white),
        'code':ParagraphStyle('code',fontName='DM',fontSize=7.5,leading=11,textColor=INK,spaceAfter=7),
        'kicker':ParagraphStyle('kicker',fontName='DB',fontSize=8.5,leading=12,textColor=TEAL,spaceAfter=8),
    }
    story=[]
    def p(text,kind='body'):story.append(Paragraph(text,styles[kind]))
    def h(text):p(text,'h1')
    def sub(text):p(text,'h2')
    def page():story.append(PageBreak())
    def fig(name,caption,width=WIDTH):
        path=args.figures/(name+'.png')
        with PILImage.open(path) as im:w,hh=im.size
        story.append(Image(str(path),width=width,height=width*hh/w))
        if caption:p(caption,'small')
    def table(headers,rows,widths):
        cells=[[Paragraph(escape(str(x)),styles['th']) for x in headers]]
        cells += [[Paragraph(escape(str(x)),styles['table']) for x in row] for row in rows]
        t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),INK),('VALIGN',(0,0),(-1,-1),'TOP'),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f3f6f8')]),
            ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
            ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),
            ('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#d4dce3'))]))
        story.append(t);story.append(Spacer(1,9))
    def v(method,B=400,key='mean_target_rmse_pp'):return lookup[B,method][key]
    def short(method):
        return {'uniform_with_replacement':'Uniform draws','frozen_prediction_uniform':'Frozen prediction',
            'faq_sequential':'Sequential FAQ','faq_batch10_scheduled':'Batch-10 FAQ',
            'faq_preplanned_initial':'Fully preplanned','faq_preplanned_scheduled':'Preplanned + schedule',
            'faq_batch10_warm10':'Batch 10 + uniform start','faq_batch10_cov4':'Batch 10 + broader prior'}[method]

    # 1. Reader-facing outcome, without hiding the replay boundary.
    p('RESEARCH REPORT  /  12 OCTOBER 2026 UTC','kicker')
    p('Batch FAQ for<br/>agent evaluation','title')
    p('Ten concurrent tasks, initialization, and a consistent evaluation protocol','h2')
    p('<b>Yes: FAQ can learn between batches of ten.</b> The corrected score estimate remains unbiased when each batch is selected from earlier information and every assigned outcome is retained. Preplanning a whole evaluation also works with a ten-worker queue; planning all draws does not require launching them all at once.')
    table(['400-draw budget','Mean score-estimation error','What changes'],[
        ['Uniform draws',f'{v("uniform_with_replacement"):.2f} percentage points','No historical prediction'],
        ['Sequential FAQ',f'{v("faq_sequential"):.2f} percentage points','Feedback after each draw'],
        ['Batch-10 FAQ',f'{v("faq_batch10_scheduled"):.2f} percentage points','Feedback after ten draws']], [128,159,WIDTH-287])
    fig('accuracy_curves','Figure 1. Same 2,294 tasks, five target agents, fourteen historical conditions per target, and 200 paired randomizations. Bands: +/-1 Monte Carlo SE. Dashed SRS control is exact, with 400 distinct tasks at the largest budget.')
    p(f'Batch 10 reduces mean RMSE by <b>{100*(1-v("faq_batch10_scheduled")/v("uniform_with_replacement")):.1f}%</b> relative to matched uniform draws at 400 draws. This is error reduction on saved outcomes, not measured GPU, time, or dollar savings. The report separates useful approximate intervals from a valid finite-sample bound.','small')

    # 2. Data transparency and the exact held-out axis.
    page();h('1  Data and what is being estimated')
    p('The bank is <b>full SWE-bench</b>: repository issue-resolution tasks requiring an agent to inspect and modify code. We use compact official result reports, not question-answering benchmarks, synthetic labels, or newly launched agents.')
    table(['Source audit','Included here','Boundary'],[
        ['2,294 canonical task IDs','17 accepted agent/system submissions','Six RAG-only submissions excluded; one inconsistent agent report excluded'],
        ['Primary cohort','15 submissions declaring one attempt','Two multi-attempt submissions excluded; models and scaffold versions differ'],
        ['Current comparison','The same five latest eligible targets as earlier','Each target is excluded from its own fourteen historical conditions'],
        ['Recorded outcome','1 if resolved, 0 otherwise under official scoring','Missing/error nonresolution is not a claim that every attempt completed normally']], [122,157,WIDTH-279])
    table(['Held-out target','Model disclosed by source','Full-bank score'],[
        ['AutoCodeRover v2.0','Claude 3.5 Sonnet (20241022)',f'{100*by_name[protocol["targets"][0]]["resolved_fraction"]:.2f}%'],
        ['Amazon Q release 20241202','Undisclosed',f'{100*by_name[protocol["targets"][1]]["resolved_fraction"]:.2f}%'],
        ['SWE-agent 1.0','Claude 3.7 Sonnet (20250219)',f'{100*by_name[protocol["targets"][2]]["resolved_fraction"]:.2f}%'],
        ['Atlassian Rovo Dev','Undisclosed',f'{100*by_name[protocol["targets"][3]]["resolved_fraction"]:.2f}%'],
        ['Sonar Foundation Agent','Claude Opus 4.5',f'{100*by_name[protocol["targets"][4]]["resolved_fraction"]:.2f}%']], [163,WIDTH-243,80])
    p('<b>Target:</b> the arithmetic mean of the 2,294 saved binary outcomes for one submission. We hide its outcome column while fitting history, reveal only selected labels during replay, and use the full column solely to measure estimation error and coverage.')
    p('This is a cross-sectional leave-one-condition-out study. Histories can include later releases and the other four report targets. It is not a chronological checkpoint experiment, and different columns need not represent different base models. Identical replay settings do not erase differences in the original agent, task, or grading protocol.')
    p('The source audit pins the official submissions commit 40f164d5 and independently matches task IDs to the official dataset revision e48e2bd1. It preserves status categories and metadata conflicts. A separate earlier sensitivity retaining common observable statuses had 1,372 tasks; it is not silently substituted for the full bank. Total source download: 14.0 MB. New paid model calls and cloud jobs: zero.','small')

    # 3. Statistical batching versus resource concurrency.
    page();h('2  How a batch of ten works')
    p('<b>Concurrency and feedback frequency are separate controls.</b> A fully preplanned list of 400 draws can run through ten workers. Batch FAQ additionally revises its next ten choices after the previous ten results are available. A barrier version has 40 feedback rounds at a 400-draw budget.')
    table(['Step','Statistical contract'],[
        ['1. Predict','Use historical factors and completed earlier batches to predict every task.'],
        ['2. Assign ten draws','Record each draw index, predicted task outcome, mean prediction, and actual selection probability before inspecting any outcome in the batch.'],
        ['3. Execute within capacity','Use at most ten workers. Cached repeated task IDs may require fewer new physical executions.'],
        ['4. Correct and retain','For every assigned draw, add its inverse-probability-weighted prediction error to the mean prediction. Retain all draws, including a uniform warmup.'],
        ['5. Update','After all batch outcomes are accounted for, update the target factor. Repeat to the fixed budget.']], [115,WIDTH-115])
    fig('estimator_equations','N is the number of benchmark tasks; m is the prediction; q is the actual draw probability; y is the observed saved outcome. Every q must be positive.')
    p('Conditional on earlier information, the expected correction equals the difference between the true bank mean and the predicted bank mean. Their sum therefore has expectation equal to the true score. Delaying feedback by ten draws does not change this identity. A shorter final batch must be weighted by its number of draws.')
    p('The displayed increment-variance estimator is also unbiased in expectation at a fixed budget. That identity does <b>not</b> make a normal confidence interval exact. The next sections report accuracy, interval width and coverage separately.')
    p('In the scheduled batch variant, factor predictions stay frozen within the batch while the predetermined draw-index schedule advances. Every actual q is retained. Drawing without replacement or silently removing duplicates would require a different proposal contract; this experiment preserves the existing with-replacement FAQ semantics.','small')

    # 4. Faithful figure definitions, explicitly different denominator.
    page();h('3  Plots inspired by the paper')
    fig('paper_style_efficiency','Figure 2. Paper-style width efficiency and the coverage of those same Eq. 9 normal intervals. Curves use the matched fixed-draw uniform baseline. Shading: +/-1 Monte Carlo SE across 200 repetitions; five target conditions remain fixed.')
    p('<b>Width-based efficiency:</b> within each repetition, average the five target interval widths for uniform sampling and for the method, square their ratio, then average those squared ratios across repetitions. A value of two is an average squared width ratio of two under this convention. It does not establish two times fewer executions or a reliable interval.')
    p('<b>Accuracy:</b> Figure 1 keeps the earlier report convention: compute RMSE separately for each target and then average the five RMSEs. The saved plot table also includes pooled RMSE, avoiding an unannounced switch between these two aggregations.')
    p(f'<b>Coverage exposes a real failure:</b> at twenty draws, batch ten has an apparent width-efficiency proxy of {v("faq_batch10_scheduled",20,"width_ess_proxy"):.2f}, but its nominal 95% Eq. 9 interval covers only {100*v("faq_batch10_scheduled",20,"eq9_coverage"):.1f}% of repeated evaluations. Narrow intervals alone would give the wrong conclusion. The negative Eq. 9 variance frequency there is {100*v("faq_batch10_scheduled",20,"eq9_negative_fraction"):.1f}%.')
    sub('Where this differs from the published experiment')
    p('The pinned paper code uses a Bernoulli-inclusion Horvitz-Thompson uniform baseline with expected budget B and a random realized count. Our controlled denominator uses exactly B with-replacement draws. We therefore label Figure 2 a <b>paper-style proxy</b>, not a reproduction of its published ESS numbers. The dashed exact SRS curve in Figure 1 provides a stronger distinct-task comparator.')
    p('Our Eq. 9 and increment normal intervals use raw endpoints; negative Eq. 9 variances are retained in diagnostics and clamped only for the square root. The original FAQ endpoint convention and the baseline clipping convention also differ. Plotting the same metric does not imply identical interval construction. Details and pinned notebook/source references are recorded in PAPER_PLOT_PROTOCOL.md.','small')

    # 5. Small predeclared adaptations, including negatives.
    page();h('4  Initialization and cold start')
    p('Ordinary FAQ starts the new target at the <b>mean historical model factor</b>, with prior covariance equal to the covariance of historical factors. The task factors stay fixed; observed target outcomes update its model factor. We tested two bounded changes without target-specific tuning.')
    table(['Variant','What it changes','100 / 400 draws: RMSE'],[
        ['Batch-10 baseline','Historical mean and covariance',f'{v("faq_batch10_scheduled",100):.2f} / {v("faq_batch10_scheduled"):.2f} points'],
        ['Uniform start','First ten draws uniform, included in B and in the estimator',f'{v("faq_batch10_warm10",100):.2f} / {v("faq_batch10_warm10"):.2f} points'],
        ['Broader prior','Multiply prior covariance by four; keep the same prior mean',f'{v("faq_batch10_cov4",100):.2f} / {v("faq_batch10_cov4"):.2f} points']], [108,WIDTH-245,137])
    fig('cold_start','Figure 3. Left: identical total budgets. Right: paired change in per-target MSE at 400 draws relative to batch 10; negative is better. Bars are +/-1.96 Monte Carlo SE, not multiplicity-adjusted evidence across models.')
    p(f'<b>Result:</b> the uniform start has no convincing overall advantage within paired Monte Carlo uncertainty. The broader prior is worse at twenty draws: {v("faq_batch10_cov4",20):.2f} versus {v("faq_batch10_scheduled",20):.2f} points. Neither change earns an automatic default. Warmup is not ten free labels, and the original policy already starts close to uniform.')
    p('<b>Three different cold starts:</b> (1) a new target on tasks with historical outcomes, tested here; (2) a shifted new target, partly represented by these releases; (3) a new task bank with no task history, not tested here. The paper addresses the third case by transferring question factors using embeddings. That requires its own agent-task features and validation; these warmup results are not that experiment.','small')
    p('These five targets were already inspected in earlier exploratory runs. Treat this as a stable regression suite, not untouched confirmatory data. Any rule for choosing an initializer should be validated on historical pseudo-targets before being evaluated on a new reserved release.','small')

    # 6. Honest guarantees and their price.
    page();h('5  What is statistically guaranteed?')
    fig('confidence_tradeoff','Figure 4. Batch-10 FAQ: approximate normal intervals versus a finite-sample Hoeffding-supermartingale interval. The width axis is logarithmic. The valid interval is clipped to [0,1]; normal intervals are not clipped.',width=WIDTH*.96)
    p('Unbiasedness is a guarantee about the average over random task assignments. Confidence coverage is a separate claim. To illustrate a genuine finite-sample guarantee, we record the range L of every possible corrected increment before its draw and use one positive lambda chosen in advance.')
    fig('bound_equation','Here alpha = 0.05. The reference width of two sets lambda; it is not an assumption that all realized support widths are at most two.')
    p('Conditional Hoeffding bounds each exponential increment; multiplying them gives a nonnegative test supermartingale. Markov bounds its two tails. Thus the score interval [estimate - radius, estimate + radius], intersected with [0,1], has at least 95% coverage at the declared fixed budget under the fixed-label sampling contract.')
    p('The predictable ranges may depend on earlier observed results. We do not optimize lambda using the observed ranges after the experiment. Doing that without a valid mixture or union-bound correction would invalidate this proof. A range bound can be wide even when empirical RMSE is good.')
    table(['Batch 10 at 400 draws','Mean full width','Observed coverage'],[
        ['Eq. 9 normal',f'{v("faq_batch10_scheduled",key="eq9_width_pp"):.1f} points',f'{100*v("faq_batch10_scheduled",key="eq9_coverage"):.1f}%'],
        ['Increment normal',f'{v("faq_batch10_scheduled",key="increment_width_pp"):.1f} points',f'{100*v("faq_batch10_scheduled",key="increment_coverage"):.1f}%'],
        ['Finite-sample bound',f'{v("faq_batch10_scheduled",key="robust_width_pp"):.1f} points',f'{100*v("faq_batch10_scheduled",key="robust_coverage"):.1f}%']], [WIDTH-206,104,102])
    p('Separate fixed-budget comparisons do not validate stopping when a normal interval becomes narrow. This is a standard bound; the existing without-replacement work with Skyler remains separate.','small')

    # 7. Resource semantics and the earlier task-count question.
    page();h('6  Ten workers and real execution')
    fig('accounting_and_size','Figure 5. Left: repeated draws can reuse a saved label, so draw count exceeds distinct labels. Right: the earlier matched 500/2,294-task comparison, with the same historical factors, showed similar FAQ accuracy at each fixed draw budget.')
    sub('A practical first implementation')
    p('Use a resource cap of ten and a statistical batch size of ten. Save the immutable assignment records, dispatch the batch through Harbor, wait for every assigned terminal outcome, form the corrections, then update. A completed low-latency task must not replace a slow assigned task in the statistical cohort.')
    p('A rolling queue could keep all ten workers busy and update from whichever earlier results are available. Its estimator can remain valid when indexed by assignment order and finalized only after all B assignments finish. However, this replay implements batch barriers, not that asynchronous executor. Completion-dependent scheduling needs its own tests before integration.')
    table(['Quantity','What this replay measures'],[
        ['Draws','Logical random assignments, including duplicates'],
        ['Distinct labels','How many saved task outcomes were accessed'],
        ['Fresh agent attempts','Not observed; a repeated task could produce a different result'],
        ['Wall time and dollars','Not measured; depend on task durations, cache policy, serving and resource limits']], [127,WIDTH-127])
    p('Preserve timeout and integration-error categories. If the evaluation protocol defines an assigned terminal status as a reward, use that rule consistently. Otherwise an unobserved reward remains missing. Do not report the mean of whichever jobs finish first or silently turn unfinished jobs into failures.','small')
    p('The earlier full-versus-500 comparison holds fitted factors fixed, so it isolates evaluation-bank size rather than the effect of having fewer tasks for factor training. It does not explain away every small-benchmark limitation.','small')

    # 8. Locked evaluation and reproducibility.
    page();h('7  Keep the evaluation protocol fixed')
    table(['Locked component','This study'],[
        ['Population and endpoint','The audited 2,294-task full-denominator saved resolution bank'],
        ['Cohort and targets','15 declared-single-attempt conditions; same five targets as the prior replay'],
        ['Historical split','Leave the target out; retain all fourteen other conditions'],
        ['Factor fit','Rank 2; 2,000 AdamW steps; seed 858; learning rate .01; weight decay .1'],
        ['Policy settings','Uniform floor .1; rho .5; gamma .5; maximum beta (beta0) 1'],
        ['Budgets and repetitions','20, 50, 100, 200, 400 draws; 200 paired randomizations each'],
        ['Randomization','Seed 20261012 with target/budget keys; common uniforms across methods'],
        ['Initialization ablations','Ten-draw uniform warmup; prior covariance multiplied by four'],
        ['Reported outcomes','RMSE, bias, interval coverage/width, paired MSE differences, distinct labels'],
        ['Integrity','Planned manifest before fitting; per-target checkpoints; source/output hashes']], [143,WIDTH-143])
    p('Each budget is a fresh fixed-horizon experiment because the FAQ schedule depends on its total budget. Curves are not prefixes of one 400-draw run. The existing 100/400 baseline seeds and factor fits are retained so controls can be checked directly against the earlier results.')
    sub('Reproduction')
    p('python3 experiments/swe-full-replay/batch10_study.py \\<br/>  --output /tmp/batch10-fresh','code')
    p('python3 experiments/swe-full-replay/build_figures.py \\<br/>  --input /tmp/batch10-fresh --output /tmp/batch10-figures','code')
    p('python3 experiments/swe-full-replay/build_report.py \\<br/>  --input /tmp/batch10-fresh --figures /tmp/batch10-figures \\<br/>  --output /tmp/batch10-report.pdf','code')
    p('Replay uses the bundled Python 3.12 / NumPy 2.3.5 environment. Plotting uses a separate ignored dependency directory so it cannot change the experiment runtime. Plot and report manifests retain versions and hashes. Repository instructions and source audit prerequisites are in the experiment README.','small')
    p('For a stronger future claim, reserve a new release or a genuine chronological checkpoint sequence, keep agent/task/grader revisions fixed, and select hyperparameters using historical validation only. Reusing this visible suite is useful for regression checking but cannot become a fresh confirmatory test by renaming the output folder.','small')

    # 9. Individual behavior and sources.
    page();h('8  Individual targets and references')
    fig('per_target_curves','Figure 6. Individual target curves expose variation hidden by the five-target average. Scores are full-bank recorded resolution rates. These are correlated model/system conditions, not five independent draws from a model population.')
    p('Small average differences between sequential FAQ and batch ten should be interpreted with paired Monte Carlo uncertainty. A cold-start variant or a fully preplanned schedule may help one target and hurt another. Keep the per-target tables and negative results when revising the implementation.','small')
    sub('Primary sources and local evidence')
    refs=[
        ('FAQ paper, Wu, Nair and Candes, arXiv v3','https://arxiv.org/abs/2601.20251v3'),
        ('FAQ source and plotting notebooks, pinned commit 10f05caa','https://github.com/skbwu/efficiently-evaluating-llms/tree/10f05caa56ee553f2a3e31195a7313e13922a71b'),
        ('Official SWE-bench agent reports, pinned commit 40f164d5','https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/test'),
        ('Canonical SWE-bench task data, pinned revision e48e2bd1','https://huggingface.co/datasets/princeton-nlp/SWE-bench/tree/e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6'),
        ('Howard et al., exponential supermartingale framework, Section 2','https://arxiv.org/html/1808.03204v5#S2')]
    for label,url in refs:p(f'<link href="{url}" color="#087f78">{escape(label)}</link>','small')
    p('Local evidence: experiments/swe-full-replay/results/2026-10-12-batch10-study/; paper plotting audit: PAPER_PLOT_PROTOCOL.md; detailed derivations: research/notes/faq-oracle-check.md, Sections 8-9. The current experiment adds local statistical replay only. Actual Harbor executor integration and measured live savings remain untested.','small')
    p('Research assistance and artifact generation: Codex. Findings, code and plots are exploratory and require author review before academic submission.','small')

    def decorate(canvas,doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#d8e0e5'));canvas.setLineWidth(.6)
        canvas.line(46,45,A4[0]-46,45)
        canvas.setFont('D',7.6);canvas.setFillColor(GRAY)
        canvas.drawString(46,32,'AGENT EVALUATION RESEARCH  |  Fixed public-outcome replay')
        canvas.drawRightString(A4[0]-46,32,str(doc.page))
        if doc.page>1:
            canvas.setFont('DB',7.5);canvas.setFillColor(TEAL)
            canvas.drawString(46,A4[1]-30,'BATCH FAQ  /  METHODS, EVIDENCE, AND LIMITS')
        canvas.restoreState()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    document=SimpleDocTemplate(str(args.output),pagesize=A4,rightMargin=46,leftMargin=46,topMargin=49,bottomMargin=57,
        title='Batch FAQ for agent evaluation',author='Agent evaluation research project',subject='Batch-ten FAQ, cold start and a locked SWE-bench replay')
    document.build(story,onFirstPage=decorate,onLaterPages=decorate)
    sourcefiles=[Path(__file__),args.input/'planned_manifest.json',args.input/'completion.json',args.figures/'figure_manifest.json',HERE/'PAPER_PLOT_PROTOCOL.md']
    provenance=dict(created_at_utc=datetime.now(timezone.utc).isoformat(),report_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        sources={str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sourcefiles})
    args.output.with_suffix('.provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print(str(args.output))


if __name__=='__main__':main()
