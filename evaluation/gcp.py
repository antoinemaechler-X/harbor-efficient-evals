"""Stage an evaluation on a temporary VM, fetch its trial evidence and release it."""

import json
import subprocess
import tarfile
import tempfile
import time
import uuid
from pathlib import Path


def run_vm(root, config, history, project, zone, hours, key):
    vm = "harbor-eval-" + uuid.uuid4().hex[:12]
    output = root / "runs" / vm
    output.mkdir(parents=True)
    (output / "config.json").write_text(json.dumps(config, indent=2))
    (output / "vm.json").write_text(json.dumps({"project": project, "zone": zone, "name": vm}))
    print(f"{vm} · {project}/{zone} · outputs in {output}", flush=True)
    gc = ["gcloud", "compute", "--quiet", "--project", project]

    def remote(command, **options):
        return subprocess.run(
            [*gc, "ssh", vm, "--zone", zone, "--ssh-flag=-oConnectTimeout=10", "--command", command],
            **options,
        )

    with tempfile.TemporaryDirectory() as scratch:
        staging = Path(scratch)
        (staging / "history.json").write_text(json.dumps(history))
        archive = staging / "evaluation.tgz"
        with tarfile.open(archive, "w:gz") as files:
            for file in [
                root / "pyproject.toml",
                root / "uv.lock",
                root / "evaluation/bootstrap.sh",
                root / "evaluation/worker.py",
                root / "experiments/single-run-history-estimator/adaptive_belief.py",
                output / "config.json",
                staging / "history.json",
            ]:
                files.add(file, arcname=file.name)
        secret = staging / "openrouter.key"
        secret.touch(mode=0o600)
        secret.write_text(key)
        subprocess.run(
            [
                *gc,
                "instances",
                "create",
                vm,
                "--zone",
                zone,
                "--machine-type=e2-standard-8"
                if config["batch_size"] > 4 and config["tasks"] > 4
                else "--machine-type=e2-standard-4",
                "--image-family=ubuntu-2404-lts-amd64",
                "--image-project=ubuntu-os-cloud",
                "--boot-disk-size=100GB" if config["tasks"] > 8 else "--boot-disk-size=50GB",
                "--boot-disk-auto-delete",
                "--no-service-account",
                "--no-scopes",
                "--max-run-duration",
                f"{hours}h",
                "--instance-termination-action=DELETE",
                "--labels=purpose=harbor-eval",
            ],
            check=True,
        )
        try:
            for _ in range(30):
                if remote("true", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                    break
                time.sleep(3)
            else:
                raise RuntimeError(f"SSH did not become available on {vm}")
            remote("umask 077 && mkdir -p ~/evaluation/results", check=True)
            subprocess.run(
                [*gc, "scp", "--zone", zone, str(archive), str(secret), f"{vm}:~/evaluation/"], check=True
            )
            job = remote("cd ~/evaluation && tar xzf evaluation.tgz && sudo bash bootstrap.sh")
            # Stream the archive directly to the caller, including any partial Harbor jobs on failure.
            partial = output / "results.tar.gz.partial"
            for attempt in range(3):
                with partial.open("wb") as stream:
                    fetch = remote("cd ~/evaluation && sudo tar czf - results", stdout=stream)
                if fetch.returncode == 0:
                    with tarfile.open(partial, "r:gz") as bundle:
                        bundle.extractall(output, filter="data")
                    partial.unlink()
                    break
                if attempt == 2:
                    raise RuntimeError(f"Could not retrieve VM results to {output}")
            job.check_returncode()
        finally:
            subprocess.run(
                [*gc, "instances", "delete", vm, "--zone", zone, "--delete-disks=all"], check=True
            )
            print(f"Deleted {vm}. Results: {output}", flush=True)
