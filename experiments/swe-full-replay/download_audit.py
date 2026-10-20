"""Audit compact official full SWE-bench reports; never run agent evaluations.

Reads pinned inventories, README/metadata, results.json and per-repository
aggregates. Raw inputs stay in the ignored research cache. No patch/log dumps.
Outputs distinguish official full-denominator submission scores from a stricter
observed-evaluation sensitivity with unknowns, preserving source status flags.
"""
import argparse
import concurrent.futures
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT/'research/cache/swe-full-audit'
REVISION = '40f164d5b8f1d249bf95a6df8b74b577fd8e519d'
REPOSITORY = 'https://github.com/SWE-bench/experiments'
API = 'https://api.github.com/repos/SWE-bench/experiments'
RAW = 'https://raw.githubusercontent.com/SWE-bench/experiments'
MAX_FILE = 1_000_000
MISSING_OR_ERROR = {'no_generation', 'no_logs', 'install_fail', 'reset_failed',
                    'test_errored', 'test_timeout', 'no_apply'}


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def git_sha(blob):
    return hashlib.sha1(f'blob {len(blob)}\0'.encode()+blob).hexdigest()


def cached_fetch(url, path, offline=False, expected_git_sha=None):
    if path.exists():
        blob = path.read_bytes()
    else:
        if offline:
            raise FileNotFoundError(f'Missing frozen source: {path}')
        request = urllib.request.Request(url, headers={'User-Agent':'agentic-evaluation-research'})
        with urllib.request.urlopen(request, timeout=45) as response:
            blob = response.read(MAX_FILE+1)
        if len(blob) > MAX_FILE:
            raise ValueError(f'Refusing source larger than one MB: {url}')
        if expected_git_sha and git_sha(blob) != expected_git_sha:
            raise ValueError(f'Git blob hash mismatch: {url}')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(blob)
    if expected_git_sha and git_sha(blob) != expected_git_sha:
        raise ValueError(f'Cached Git blob hash mismatch: {path}')
    return blob


def download_sources(offline):
    inventory_url=f'{API}/contents/evaluation/test?ref={REVISION}'
    inventory=json.loads(cached_fetch(inventory_url,CACHE/'inventory.json',offline))
    runs=[r for r in inventory if r['type']=='dir' and '_rag_' not in r['name']]
    sources=[dict(path=str((CACHE/'inventory.json').relative_to(ROOT)),url=inventory_url)]

    def download(run):
        folder=CACHE/run['name']
        tree_url=f'{API}/git/trees/{run["sha"]}'
        tree=json.loads(cached_fetch(tree_url,folder/'file_inventory.json',offline))
        records=[dict(path=str((folder/'file_inventory.json').relative_to(ROOT)),url=tree_url)]
        results_sha=next(item['sha'] for item in tree['tree'] if item['path']=='results')
        results_url=f'{API}/git/trees/{results_sha}'
        results_tree=json.loads(cached_fetch(results_url,folder/'result_inventory.json',offline))
        records.append(dict(path=str((folder/'result_inventory.json').relative_to(ROOT)),url=results_url))
        for name in ['README.md','metadata.yaml','results.json','resolved_by_repo.json']:
            is_result=name.endswith('.json')
            listing=results_tree['tree'] if is_result else tree['tree']
            entry=next(item for item in listing if item['path']==name)
            if entry['size']>MAX_FILE:raise ValueError(f'Oversized source: {entry}')
            remote=('results/' if is_result else '')+name
            url=f'{RAW}/{REVISION}/evaluation/test/{run["name"]}/{remote}'
            cached_fetch(url,folder/name,offline,entry['sha'])
            records.append(dict(path=str((folder/name).relative_to(ROOT)),url=url,git_blob_sha=entry['sha']))
        return records

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for records in pool.map(download,runs):sources.extend(records)
    for remote in ['README.md','analysis/get_results.py']:
        path=CACHE/remote.replace('/','__')
        url=f'{RAW}/{REVISION}/{remote}'
        cached_fetch(url,path,offline)
        sources.append(dict(path=str(path.relative_to(ROOT)),url=url))
    for source in sources:
        blob=(ROOT/source['path']).read_bytes()
        source.update(bytes=len(blob),sha256=sha256(blob))
    return inventory,runs,sources


def scalar(text, key, default=None):
    match=re.search(r'^  '+re.escape(key)+r':\s*([^\n]*)$',text,re.M)
    if not match:return default
    value=match.group(1).strip().strip("'\"")
    return None if value in ('null','') else value


def metadata(text, run):
    models=re.search(r'^  model:\s*\n((?:  - [^\n]*\n)+)',text,re.M)
    model_ids=re.findall(r'^  - (.+)$',models.group(1),re.M) if models else []
    attempts=re.search(r'^    attempts: ([^\n]+)$',text,re.M)
    attempts=attempts.group(1).strip("'\" ") if attempts else None
    agent=scalar(text,'agent','Unspecified')
    family=('SWE-agent' if agent.startswith('SWE-agent') else
            'AutoCodeRover' if agent.startswith('AutoCodeRover') else agent)
    date=f'{run[:4]}-{run[4:6]}-{run[6:8]}'
    flags=[]
    if re.search(r'^warning: true$',text,re.M):flags.append('official_metadata_warning')
    if attempts!='1':flags.append('not_declared_single_attempt')
    for model in model_ids:
        date_tokens=re.findall(r'(20\d{2})-?(\d{2})-?(\d{2})',model)
        if any('-'.join(parts)>date for parts in date_tokens):
            flags.append('model_revision_date_after_submission_date')
    return dict(condition=run,name=scalar(text,'name',run),date=date,
                date_definition='submission_directory_prefix; not verified training-step or execution timestamp',
                scaffold=agent,scaffold_family=family,model=model_ids,
                model_display=scalar(text,'model_display','Unspecified'),
                model_org=scalar(text,'model_org','Undisclosed'),
                agent_org=scalar(text,'agent_org',scalar(text,'org','Unspecified')),
                attempts=attempts,checked_metadata=scalar(text,'checked')=='true',
                flags=sorted(set(flags)),genuine_training_checkpoint=False,
                protocol_identity='submission metadata only; scaffold/task/grader revision equality unverified')


def classify(data, universe):
    """Return honest recorded states and conservative observed binary labels."""
    sets={name:set(ids) for name,ids in data.items()}
    compact=set(data)=={'no_generation','no_logs','resolved'}
    status={}
    observed={}
    for task in universe:
        flags=[name for name in data if task in sets[name]]
        status[task]='|'.join(flags) if flags else ('evaluated_unresolved' if compact else 'unlisted_legacy')
        if task in sets['resolved']:
            observed[task]=1
        elif any(task in sets.get(name,set()) for name in MISSING_OR_ERROR):
            observed[task]=None
        elif compact or task in sets.get('applied',set()):
            observed[task]=0
        else:
            observed[task]=None
    return status,observed


def write_csv(path, fieldnames, rows):
    stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=fieldnames)
    writer.writeheader();writer.writerows(rows)
    path.write_text(stream.getvalue())


def normalize(inventory,runs,sources,output,canonical_path):
    # A public report explicitly partitions the full2294 denominator. Compare
    # against an independent canonical ID anchor whenever supplied.
    anchor_name='20240509_amazon-q-developer-agent-20240430-dev'
    anchor=json.loads((CACHE/anchor_name/'results.json').read_bytes())
    a,b=set(anchor['generated']),set(anchor['no_generation'])
    if a&b or len(a|b)!=2294:raise ValueError('Canonical candidate partition invalid')
    universe=sorted(a|b)
    canonical=dict(method='Official Amazon20240509 generated/no_generation disjoint partition, checked against all accepted per-repo denominators',source=anchor_name)
    if canonical_path:
        raw=json.loads(canonical_path.read_text())
        independent=raw if isinstance(raw,list) else raw['task_ids']
        if sorted(independent)!=universe:raise ValueError('Independent canonical ID mismatch')
        canonical.update(independent_ids=str(canonical_path.relative_to(ROOT)),independent_sha256=sha256(canonical_path.read_bytes()))
    repo_counts={}
    for task in universe:
        repo=task.rsplit('-',1)[0].replace('__','/')
        repo_counts[repo]=repo_counts.get(repo,0)+1
    conditions=[];excluded=[];values={};statuses={};observed={}
    for run in runs:
        name=run['name'];folder=CACHE/name
        data=json.loads((folder/'results.json').read_bytes())
        aggregates=json.loads((folder/'resolved_by_repo.json').read_bytes())
        entry=metadata((folder/'metadata.yaml').read_text(),name)
        if any(not isinstance(v,list) or any(not isinstance(t,str) for t in v) for v in data.values()):
            raise ValueError(f'Unexpected report schema: {name}')
        sets={k:set(v) for k,v in data.items()}
        union=set.union(*sets.values())
        resolved=sets['resolved']
        aggregate_total=sum(r['total'] for r in aggregates.values())
        aggregate_resolved=sum(r['resolved'] for r in aggregates.values())
        issues=[]
        if aggregate_total!=len(universe):issues.append('official_denominator_not2294')
        if aggregate_resolved!=len(resolved):issues.append('aggregate_resolved_vs_unique_ID_conflict')
        if union-set(universe):issues.append('reported_ID_outside_canonical_bank')
        if {k:v['total'] for k,v in aggregates.items()}!=repo_counts:issues.append('per_repo_denominator_conflict')
        actual_by_repo={r:sum(task in resolved for task in universe if task.rsplit('-',1)[0].replace('__','/')==r) for r in repo_counts}
        if {k:v['resolved'] for k,v in aggregates.items()}!=actual_by_repo:issues.append('per_repo_resolved_conflict')
        conflict=set.union(*(sets.get(k,set()) for k in MISSING_OR_ERROR)) & resolved
        if conflict:issues.append('resolved_overlaps_explicit_error_or_missing')
        entry.update(population=len(universe),reported_aggregate_population=aggregate_total,
                     reported_aggregate_resolved=aggregate_resolved,resolved_unique=len(resolved),
                     report_schema='compact_full_bank' if set(data)=={'no_generation','no_logs','resolved'} else 'legacy_detailed',
                     source_status_counts={k:len(v) for k,v in data.items()},
                     unique_status_counts={k:len(v) for k,v in sets.items()},
                     duplicate_status_counts={k:len(data[k])-len(v) for k,v in sets.items() if len(data[k])!=len(v)},
                     explicitly_listed_unique_ids=len(union),unlisted_ids=len(set(universe)-union),
                     source_files=[s['path'] for s in sources if '/'+name+'/' in s['path']],
                     scoring_contract='official full-bank resolved count divided by2294; nonresolved includes missing/integration cases and is not a completed-run-success estimand')
        if issues:
            entry.update(accepted=False,exclusion_reasons=issues)
            excluded.append(entry);continue
        status,strict=classify(data,universe)
        entry.update(accepted=True,recorded_score_complete=len(universe),
                     observed_sensitivity_nonmissing=sum(v is not None for v in strict.values()),
                     observed_sensitivity_missing=sum(v is None for v in strict.values()),
                     resolved_fraction=len(resolved)/len(universe))
        conditions.append(entry)
        values[name]={task:int(task in resolved) for task in universe}
        statuses[name]=status;observed[name]=strict
    names=[r['condition'] for r in conditions]
    for filename,banks in [('outcomes.csv',values),('statuses.csv',statuses),('observed_outcomes.csv',observed)]:
        write_csv(output/filename,['task_id']+names,[dict(task_id=task,**{name:('NaN' if banks[name][task] is None else banks[name][task]) for name in names}) for task in universe])
    cohorts={
        'all_accepted_submissions':names,
        'declared_single_attempt':[r['condition'] for r in conditions if r['attempts']=='1'],
        'single_attempt_without_metadata_warnings':[r['condition'] for r in conditions if r['attempts']=='1' and 'official_metadata_warning' not in r['flags']],
        'swe_agent_family':[r['condition'] for r in conditions if r['scaffold_family']=='SWE-agent'],
        'swe_agent_original_metadata_agent':[r['condition'] for r in conditions if r['scaffold']=='SWE-agent'],
        'amazon_releases':[r['condition'] for r in conditions if r['scaffold_family']=='Amazon Q Developer Agent' and r['attempts']=='1']}
    cohort_records={}
    for name,selected in cohorts.items():
        common=[task for task in universe if all(observed[c][task] is not None for c in selected)]
        cohort_records[name]=dict(conditions=selected,condition_count=len(selected),recorded_score_tasks=len(universe),
                                  common_observed_tasks=len(common),common_observed_task_ids=common,
                                  caveat='Model/system release conditions, not genuine training checkpoints; revisions/protocols heterogeneous')
    audit=dict(repository=REPOSITORY,revision=REVISION,date_local='2026-10-11',
               inventory_candidates=len(inventory),rag_excluded=[r['name'] for r in inventory if '_rag_' in r['name']],
               agentic_candidates=len(runs),accepted=len(conditions),excluded=excluded,
               canonical_task_ids=canonical,
               endpoint='Fixed recorded full-denominator submission-resolution indicator, not model success probability or completed-attempt-only performance',
               score_contract_source=f'{RAW}/{REVISION}/analysis/get_results.py',
               score_contract_support='Loop all dataset instances; count each repository denominator; append resolved only for resolved report; overall rate=len(resolved)/len(swebench). Legacy reports additionally verified against per-repo full denominators and unique resolved counts.',
               observed_sensitivity='Drop explicitly listed no_generation/no_logs/install/reset/test errors/timeouts/no_apply and legacy unlisted or unclassified generated items. Compact schemas do not expose every failure cause; this is a conservative observable-status restriction, not proof every retained attempt completed normally.',
               chronology='Submission dates/releases, not training iterations. One model revision date is later than submission prefix; metadata retained verbatim and flagged.',
               sources_bytes=sum(s['bytes'] for s in sources),sources=sources)
    (output/'conditions.json').write_text(json.dumps(conditions,indent=2)+'\n')
    (output/'cohorts.json').write_text(json.dumps(cohorts,indent=2)+'\n')
    (output/'cohort_audit.json').write_text(json.dumps(cohort_records,indent=2)+'\n')
    chronology_exclusions={r['condition']:'Metadata model revision date is after submission directory date; preserve verbatim but omit from chronological history and targets'
                           for r in conditions if 'model_revision_date_after_submission_date' in r['flags']}
    (output/'chronology_exclusions.json').write_text(json.dumps(chronology_exclusions,indent=2)+'\n')
    (output/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    (output/'task_ids.json').write_text(json.dumps(universe,indent=2)+'\n')
    print(json.dumps(dict(tasks=len(universe),accepted=len(conditions),excluded=len(excluded),sources_bytes=audit['sources_bytes'],
                          cohorts={k:{x:v[x] for x in ['condition_count','common_observed_tasks']} for k,v in cohort_records.items()}),indent=2))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--output',type=Path,default=HERE/'results')
    parser.add_argument('--canonical-ids',type=Path)
    args=parser.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        raise FileExistsError(f'Preserving completed evidence; choose a fresh output: {args.output}')
    inventory,runs,sources=download_sources(args.offline)
    args.output.mkdir(parents=True,exist_ok=True)
    normalize(inventory,runs,sources,args.output,args.canonical_ids.resolve() if args.canonical_ids else None)
    write_source_manifest(args.output,args.canonical_ids.resolve() if args.canonical_ids else None,sources)


def write_source_manifest(output,canonical_path,sources):
    """Finish source provenance separately from outcome evidence."""
    path=output/'source_manifest.json'
    if path.exists():raise FileExistsError(f'Preserving completed source manifest: {path}')
    canonical=None
    if canonical_path:
        provenance=canonical_path.parent/'canonical_provenance.json'
        if provenance.exists():
            canonical=json.loads(provenance.read_text())
            if canonical['ids_sha256']!=sha256(canonical_path.read_bytes()):
                raise ValueError('Canonical source IDs hash mismatch')
            target=output/'canonical_provenance.json'
            if target.exists():raise FileExistsError(target)
            target.write_bytes(provenance.read_bytes())
    source_names=['outcomes.csv','observed_outcomes.csv','statuses.csv','conditions.json','cohorts.json',
                  'cohort_audit.json','chronology_exclusions.json','audit.json','task_ids.json']
    if canonical:source_names.append('canonical_provenance.json')
    files=[output/name for name in source_names]+[Path(__file__)]
    manifest=dict(date_local='2026-10-11',date_utc='2026-10-12',
                  repository=REPOSITORY,repository_revision=REVISION,
                  compact_report_and_inventory_bytes=sum(s['bytes'] for s in sources),
                  canonical_dataset=canonical,
                  canonical_dataset_download_bytes=canonical['download_bytes'] if canonical else 0,
                  total_source_bytes=sum(s['bytes'] for s in sources)+(canonical['download_bytes'] if canonical else 0),
                  raw_sources=sources,
                  files={str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=sha256(p.read_bytes())) for p in files},
                  costs='No model inference, paid APIs, cloud jobs, or collaborator contact; canonical Parquet extracted using temporary isolated DuckDB1.4.3, project dependencies unchanged')
    path.write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    main()
