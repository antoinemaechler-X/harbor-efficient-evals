"""Fetch compact public outcome tables only; never execute agent evaluations.

Pinned inventory selection: all Verified mini-SWE-agent v2.0.0 directories at
the recorded commit. No outcome-based filtering. Standard-library-only.
"""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request
import urllib.error

HERE = Path(__file__).resolve().parent
REVISION = "40f164d5b8f1d249bf95a6df8b74b577fd8e519d"
API = "https://api.github.com/repos/SWE-bench/experiments"
RAW = "https://raw.githubusercontent.com/SWE-bench/experiments"


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "historical-evaluation-research"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main():
    root = HERE / "raw/swe-v2"
    manifest_path = HERE / "results/swe_download_manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if manifest["revision"] != REVISION:
            raise ValueError("Existing manifest is a different revision; use a separate destination")
        for record in manifest["files"]:
            if record["file"]:
                path = HERE / record["file"]
                if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
                    raise ValueError(f"Frozen source missing or modified: {path}")
        print(json.dumps(dict(runs=len(manifest["runs"]), bytes=manifest["downloaded_bytes"], status="verified_existing_frozen_download")))
        return
    root.mkdir(parents=True, exist_ok=True)
    inventory_url = f"{API}/contents/evaluation/verified?ref={REVISION}"
    inventory_bytes = fetch(inventory_url)
    inventory = json.loads(inventory_bytes)
    runs = sorted(r["name"] for r in inventory if "_mini-v2.0.0_" in r["name"])
    (root / "inventory.json").write_bytes(inventory_bytes)

    def download(run):
        records = []
        directory = root / run
        directory.mkdir(exist_ok=True)
        for filename in ("metadata.yaml", "per_instance_details.json"):
            url = f"{RAW}/{REVISION}/evaluation/verified/{run}/{filename}"
            path = directory / filename
            try:
                blob = path.read_bytes() if path.exists() else fetch(url)
            except urllib.error.HTTPError as error:
                if error.code != 404:
                    raise
                records.append(dict(run=run, url=url, http_status=404, file=None, bytes=0))
                continue
            if not path.exists():
                path.write_bytes(blob)
            records.append(dict(run=run, file=str(path.relative_to(HERE)), url=url,
                                bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest()))
        return records

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        files = [record for rows in pool.map(download, runs) for record in rows]
    manifest = dict(retrieved_utc="2026-10-12", revision=REVISION,
                    repository="https://github.com/SWE-bench/experiments",
                    selection="All evaluation/verified directories containing _mini-v2.0.0_ at pinned revision",
                    inventory_url=inventory_url,
                    inventory_sha256=hashlib.sha256(inventory_bytes).hexdigest(),
                    runs=runs, files=files, downloaded_bytes=sum(x["bytes"] for x in files))
    results = HERE / "results"
    results.mkdir(exist_ok=True)
    (results / "swe_download_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(dict(runs=len(runs), bytes=manifest["downloaded_bytes"])))


if __name__ == "__main__":
    main()
