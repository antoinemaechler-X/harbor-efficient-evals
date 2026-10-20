"""Download a bounded public evaluation sample, pinning every source revision."""
import concurrent.futures
import hashlib
import json
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parents[2] / 'research/cache/openthoughts-audit'

def get(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()

def download(repo):
    folder = CACHE / repo.replace('/', '__')
    folder.mkdir(exist_ok=True)
    meta = json.loads(get('https://huggingface.co/api/datasets/' + repo))
    (folder / 'metadata.json').write_text(json.dumps(meta, indent=2))
    files = []
    for item in meta.get('siblings', []):
        name = item['rfilename']
        if not name.endswith('.parquet'):
            continue
        dest = folder / name.replace('/', '__')
        if not dest.exists():
            dest.write_bytes(get(f'https://huggingface.co/datasets/{repo}/resolve/{meta["sha"]}/{name}'))
        files.append({'path': str(dest), 'bytes': dest.stat().st_size,
                      'sha256': hashlib.sha256(dest.read_bytes()).hexdigest()})
    return {'repo': repo, 'revision': meta['sha'], 'files': files}

if __name__ == '__main__':
    records = json.loads((CACHE / 'terminal-bench-2.json').read_text())
    selected = [x['id'] for x in records if 'penfever-nl2bash-' in x['id'] and 'ep-restore' in x['id']]
    selected += [x['id'] for x in records if x['id'].startswith('DCAgent2/dcagent2-terminal-bench-2-')][:20]
    selected += [x['id'] for x in json.loads((CACHE / 'tblite.json').read_text())]
    selected += ['DCAgent2/eval-terminal-bench-2.0-gpt-5-nano-2025-08-07-20260113_145348-traces']
    selected += [x['id'] for x in json.loads((CACHE / 'eval-terminal.json').read_text())
                 if 'eval-laion_100k_' in x['id']]
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(download, repo): repo for repo in dict.fromkeys(selected)}
        for future in concurrent.futures.as_completed(futures):
            try:
                result = future.result()
            except Exception as error:
                result = {'repo': futures[future], 'error': str(error)}
            results.append(result)
            print(result['repo'], sum(f['bytes'] for f in result.get('files', [])), result.get('error', ''), flush=True)
    (CACHE / 'download-manifest.json').write_text(json.dumps(results, indent=2))
