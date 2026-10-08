"""Cache public research sources and provenance. Never overwrites cached bytes."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent

def fetch(item):
    target = ROOT / 'cache' / item['file']
    target.parent.mkdir(parents=True, exist_ok=True)
    meta = target.with_suffix(target.suffix + '.json')
    if target.exists():
        if not meta.exists():
            return {'file': item['file'], 'status': 'error',
                    'error': 'Existing bytes lack provenance; not overwriting.'}
        recorded = json.loads(meta.read_text())
        if recorded['url'] != item['url'] or sha256(target.read_bytes()).hexdigest() != recorded['sha256']:
            return {'file': item['file'], 'status': 'error',
                    'error': 'Existing cache differs from provenance; not overwriting.'}
        return {'file': item['file'], 'status': 'cached'}
    try:
        req = Request(item['url'], headers={'User-Agent': 'CS329Z-research-cache/0.1'})
        with urlopen(req, timeout=60) as response:
            data = response.read()
            final_url = response.url
            content_type = response.headers.get('Content-Type')
        target.write_bytes(data)
        meta.write_text(json.dumps({**item, 'resolved_url': final_url,
            'retrieved_at': datetime.now(timezone.utc).isoformat(),
            'sha256': sha256(data).hexdigest(), 'bytes': len(data),
            'content_type': content_type}, indent=2) + '\n')
        return {'file': item['file'], 'status': 'downloaded', 'bytes': len(data)}
    except Exception as exc:
        return {'file': item['file'], 'status': 'error', 'error': str(exc)}

if __name__ == '__main__':
    items = json.loads((ROOT / 'sources' / 'downloads.json').read_text())
    selected = set(sys.argv[1:])
    if selected:
        items = [x for x in items if x['file'] in selected]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(fetch, items):
            print(json.dumps(result), flush=True)
