#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../../.."
mkdir -p experiments/harbor-tb4/results/luna-repeat-cloud
# This downloads only outputs. Credentials live outside this directory on the VM.
# A stopped VM must first be started; the eval service is deliberately not enabled
# at boot, so starting it for retrieval does not re-run the experiment.
python3 - <<'PY'
import pathlib, shlex, subprocess
cmd = subprocess.check_output([
    'gcloud', 'compute', 'ssh', 'harbor-tb4-qwen',
    '--project=harbor-efficient-evals-261008', '--zone=us-central1-a',
    '--quiet', '--dry-run'], text=True)
args = shlex.split(cmd)
target = args.pop()
args = [arg for arg in args if arg != '-t']
dest = pathlib.Path('experiments/harbor-tb4/results/luna-repeat-cloud/results')
dest.mkdir(parents=True, exist_ok=True)
# Verifier files can be root-only. Read them with sudo on the dedicated VM,
# without changing their permissions or downloading the credential directory.
subprocess.run(['rsync', '-a', '--rsync-path=sudo rsync', '-e', shlex.join(args),
                target + ':/opt/harbor-luna-repeat/results/', str(dest) + '/'], check=True)
PY
