"""Validate the local cache and write a small, versionable provenance inventory."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def snapshot():
    inventory = []
    for item in json.loads((ROOT/'sources'/'downloads.json').read_text()):
        payload = ROOT/'cache'/item['file']
        metadata = payload.with_suffix(payload.suffix+'.json')
        if not payload.exists() or not metadata.exists():
            raise ValueError(f'Missing cached source or metadata: {item["file"]}')
        meta = json.loads(metadata.read_text())
        digest = sha256(payload.read_bytes()).hexdigest()
        if digest != meta['sha256'] or item['url'] != meta['url']:
            raise ValueError(f'Cached source differs from recorded provenance: {item["file"]}')
        # Original public URLs are sufficient; avoid persisting temporary CDN
        # redirect query strings in the tracked inventory.
        record = {k: meta[k] for k in ['file','url','retrieved_at','sha256','bytes','content_type']}
        if payload.suffix == '.pdf':
            extracted = payload.with_suffix('.txt')
            if extracted.exists():
                record['extracted_text'] = {
                    'file': extracted.name,
                    'sha256': sha256(extracted.read_bytes()).hexdigest(),
                    'method': 'pdftotext -layout',
                }
        inventory.append(record)
    target = ROOT/'sources'/'cache-inventory.json'
    target.write_text(json.dumps(inventory, indent=2)+'\n')
    print(f'Validated {len(inventory)} cached public sources; wrote {target.name}.')


if __name__ == '__main__':
    snapshot()
