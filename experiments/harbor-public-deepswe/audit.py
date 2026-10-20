"""Download/audit public Hub trial tables; never launches Harbor or inference.

Python standard library. Public server-rendered JSON is data, never executed.
Raw HTML is cached and compact evidence is written once, without overwrites.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import statistics
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CACHE = ROOT / 'research/cache/harbor-public-deepswe-2026-10-12'
OUT = HERE / 'results/2026-10-12'
JOBS = {
    'pi': 'cd7d8de6-c152-48de-9840-b22bbea96d99',
    'codex': 'e20ecafd-695a-417c-90f5-35fd36d2786f',
    'unreal-agent': '2311ca63-2929-49eb-ba0c-0084ef31ba8b',
}


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def write_once(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != blob:
            raise FileExistsError(f'Refusing to change saved evidence: {path}')
    else:
        with path.open('xb') as stream:
            stream.write(blob)


def rsc(html):
    chunks = []
    for match in re.finditer(r'self\.__next_f\.push\((.*?)\)</script>', html):
        value = json.loads(match.group(1))
        if len(value) > 1 and isinstance(value[1], str):
            chunks.append(value[1])
    return ''.join(chunks)


def field(text, name):
    match = re.search('"' + re.escape(name) + '":', text)
    if not match:
        raise ValueError(f'Missing public data field {name}')
    return json.JSONDecoder().raw_decode(text[match.end():])[0]


def metric(trial, name):
    entries = (trial.get('evals') or {}).get(name, {}).get('metrics', [])
    values = [entry[name] for entry in entries if name in entry]
    if len(values) > 1:
        raise ValueError(f'Duplicate metric: {name}')
    return values[0] if values else None


def seconds(start, end):
    if start is None or end is None:
        return None
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()


def csv_bytes(rows):
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode()


def run(download=False):
    if OUT.exists():
        raise FileExistsError(f'Completed evidence exists: {OUT}')
    sources, rows, summaries = [], [], []
    banks = []
    for scaffold, job_id in JOBS.items():
        trials, job, page, pages = [], None, 1, 1
        while page <= pages:
            url = f'https://hub.harborframework.com/jobs/{job_id}?page={page}&tab=trials'
            path = CACHE / f'{scaffold}-page{page}.html'
            if not path.exists():
                if not download:
                    raise FileNotFoundError(f'Use --download to fetch {url}')
                blob = urllib.request.urlopen(url, timeout=45).read()
                write_once(path, blob)
            blob = path.read_bytes()
            sources.append(dict(url=url, path=str(path.relative_to(ROOT)),
                                bytes=len(blob), sha256=sha(blob)))
            text = rsc(blob.decode())
            payload = field(text, 'initialTrials')
            assert payload['page'] == page
            pages = payload['total_pages']
            trials.extend(payload['items'])
            if job is None:
                job = field(text, 'job')
            page += 1
        assert len(trials) == payload['total'] == 339
        assert len({t['id'] for t in trials}) == len(trials)
        counts = Counter(t['task_name'] for t in trials)
        assert len(counts) == 113 and set(counts.values()) == {3}
        banks.append(set(counts))
        group = []
        for trial in trials:
            reward = metric(trial, 'reward')
            assert reward is None or reward in (0, 1)
            row = dict(job_id=job_id, scaffold=scaffold,
                       trial_id=trial['id'], task_id=trial['task_name'],
                       trial_name=trial['name'], model=trial['model_name'],
                       agent_version=trial['agent_version'], status=trial['status'],
                       error_type=trial['error_type'], is_scored=trial['is_scored'],
                       execution_attempt=trial['attempt'],
                       display_reward=trial['reward'], binary_reward=reward,
                       f2p=metric(trial, 'f2p'), p2p=metric(trial, 'p2p'),
                       partial=metric(trial, 'partial'),
                       started_at=trial['started_at'], finished_at=trial['finished_at'],
                       elapsed_seconds=seconds(trial['started_at'], trial['finished_at']),
                       cost_usd=trial['cost_usd'],
                       input_tokens=trial['input_tokens'], output_tokens=trial['output_tokens'],
                       cache_tokens=trial['cache_tokens'])
            rows.append(row)
            group.append(row)
        durations = [x['elapsed_seconds'] for x in group if x['elapsed_seconds'] is not None]
        labels = [x['binary_reward'] for x in group if x['binary_reward'] is not None]
        costs = [x['cost_usd'] for x in group if x['cost_usd'] is not None]
        summaries.append(dict(
            scaffold=scaffold, job_id=job_id, job_name=job['name'],
            n_trials=len(group), n_tasks=len(counts), repeats_per_task=3,
            model_names=sorted({x['model'] for x in group}),
            agent_versions=sorted({x['agent_version'] for x in group}),
            status_counts=dict(Counter(x['status'] for x in group)),
            error_counts=dict(Counter(x['error_type'] for x in group)),
            scored_binary_labels=len(labels), binary_successes=sum(labels),
            binary_mean_observed=statistics.mean(labels),
            duration_count=len(durations), mean_trial_minutes=statistics.mean(durations)/60,
            median_trial_minutes=statistics.median(durations)/60,
            min_trial_minutes=min(durations)/60, max_trial_minutes=max(durations)/60,
            job_elapsed_hours=seconds(job['started_at'], job['finished_at'])/3600,
            cost_count=len(costs), recorded_cost_total_usd=sum(costs) if costs else None,
            public_config={k:job['config'][k] for k in ['agents','datasets','n_attempts','n_concurrent_trials','environment']},
        ))
    assert all(bank == banks[0] for bank in banks)
    assert len({json.dumps(s['public_config']['datasets'],sort_keys=True) for s in summaries}) == 1
    matrix = []
    for task in sorted(banks[0]):
        item = {'task_id':task}
        for scaffold in JOBS:
            labels = [r['binary_reward'] for r in rows if r['task_id']==task and r['scaffold']==scaffold]
            item[scaffold+'_observed_count'] = sum(v is not None for v in labels)
            item[scaffold+'_mean3'] = statistics.mean(labels) if all(v is not None for v in labels) else None
        matrix.append(item)
    write_once(OUT/'trials.csv', csv_bytes(rows))
    write_once(OUT/'task_means.csv', csv_bytes(matrix))
    manifest = dict(
        fetched_at_utc=datetime.now(timezone.utc).isoformat(),
        source_script_sha256=sha(Path(__file__).read_bytes()),
        sources=sources, jobs=summaries, identical_task_ids=True,
        total_trials=len(rows), total_source_bytes=sum(s['bytes'] for s in sources),
        caveats=[
            'One model, three different scaffolds; not a multi-base-model history.',
            'Three logical task repetitions per job; execution_attempt is retry metadata, not a cross-job replicate index.',
            'binary_reward comes from named reward metric, not display_reward (default f2p).',
            'Missing binary rewards remain blank; never converted to zero.',
            'Task means target these three saved repetitions, not fresh-run expected success.',
            'Trial duration includes the recorded trial lifecycle, not pure model inference time.',
            'Same dataset digest is checked at job-config level; per-trial locks/content hashes not downloaded.',
            'Historical recorded costs are not new spending; no job launched.',
        ],
        outputs={p.name:sha(p.read_bytes()) for p in [OUT/'trials.csv',OUT/'task_means.csv']},
    )
    write_once(OUT/'manifest.json', (json.dumps(manifest,indent=2)+'\n').encode())
    print(json.dumps({'jobs':summaries,'total_source_bytes':manifest['total_source_bytes']},indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    run(parser.parse_args().download)
