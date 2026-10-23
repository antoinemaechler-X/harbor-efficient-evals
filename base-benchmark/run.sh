#!/usr/bin/env bash
# Run a Harbor job into results/jobs, then rebuild the result tables.
# Usage: ./run.sh -d <dataset>@<ref> -m <model> [any other `harbor run` flags]
# The agent defaults to terminus-2 unless -a or -c is given.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

if [[ ! -f .env ]]; then
  echo "Missing .env: copy .env.example to .env and add your key." >&2
  exit 2
fi

# Docker rejects mount paths containing ":", and this repo's path has one, so
# raw jobs live outside the repo and results/jobs links to them.
jobs_dir="${HARBOR_JOBS_DIR:-$HOME/harbor-jobs/base-benchmark}"
if [[ "$jobs_dir" == *:* ]]; then
  echo "HARBOR_JOBS_DIR must not contain ':' ($jobs_dir)." >&2
  exit 2
fi
mkdir -p "$jobs_dir" results
if [[ ! -e results/jobs ]]; then
  ln -s "$jobs_dir" results/jobs
elif [[ ! -L results/jobs ]]; then
  echo "results/jobs must be a link to $jobs_dir; move its contents there first." >&2
  exit 2
fi

agent=(-a terminus-2)
for arg in "$@"; do
  case "$arg" in
    -o|--jobs-dir|--jobs-dir=*|--env-file|--env-file=*)
      echo "run.sh sets the jobs directory and env file itself; drop $arg." >&2
      exit 2 ;;
    -a|--agent|--agent=*|-c|--config|--config=*) agent=() ;;
  esac
done

status=0
.venv/bin/harbor run ${agent[@]+"${agent[@]}"} -o "$jobs_dir" --env-file .env "$@" || status=$?
.venv/bin/python collect.py
exit "$status"
