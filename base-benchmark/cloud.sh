#!/usr/bin/env bash
# Run ./run.sh on a Google Cloud VM instead of local Docker.
#
#   ./cloud.sh setup <project-id> <billing-account-id>  one-time project setup
#   ./cloud.sh run <run.sh arguments>                   create a VM and start the job
#   ./cloud.sh status [vm]                              VM state, progress and scores
#   ./cloud.sh logs [vm]                                follow the job log
#   ./cloud.sh view [vm]                                harbor view at http://127.0.0.1:8088
#   ./cloud.sh fetch [vm]                               copy jobs to ~/harbor-jobs/base-benchmark
#   ./cloud.sh stop [vm]                                stop the VM now (ends the job)
#   ./cloud.sh delete [vm] [--force]                    delete a fetched VM and its disk
#   ./cloud.sh list | ssh [vm]
#
# The VM stops itself two minutes after the job ends, and Google stops it after
# MAX_RUN regardless. [vm] defaults to the most recently created VM.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

if [[ -f cloud.env ]]; then source cloud.env; fi
ZONE="${GCP_ZONE:-us-central1-a}"
MACHINE="${MACHINE_TYPE:-e2-standard-16}"
DISK_GB="${DISK_GB:-200}"
MAX_RUN="${MAX_RUN:-24h}"
LOCAL_JOBS="${HARBOR_JOBS_DIR:-$HOME/harbor-jobs/base-benchmark}"
REMOTE=/opt/base-benchmark
REMOTE_JOBS=/opt/harbor-jobs
STATE=.cloud-vms

die() { echo "$*" >&2; exit 1; }
gc() {
  [[ -n "${GCP_PROJECT:-}" ]] || die "Set GCP_PROJECT in cloud.env (see ./cloud.sh setup)."
  gcloud --project "$GCP_PROJECT" "$@"
}
on_vm() { local vm=$1; shift; gc compute ssh "$vm" --zone "$ZONE" --quiet --command "$*"; }
vm_state() { gc compute instances describe "$1" --zone "$ZONE" --format 'value(status)'; }
pick_vm() {
  local vm="${1:-}"
  [[ -n "$vm" ]] || vm=$(tail -n 1 "$STATE" 2>/dev/null || true)
  [[ -n "$vm" ]] || die "No VM given and none recorded in $STATE."
  echo "$vm"
}
wait_ready() {
  echo "Waiting for $1 to finish booting and installing Docker (a few minutes)..."
  for _ in $(seq 60); do
    if on_vm "$1" "test -f /var/lib/harbor-vm-ready" 2>/dev/null; then return; fi
    sleep 10
  done
  die "$1 is not ready after 10 minutes; inspect it with ./cloud.sh ssh $1"
}

setup() {
  local project=${1:?project id} billing=${2:?billing account id}
  gcloud projects describe "$project" >/dev/null 2>&1 || gcloud projects create "$project" --name "Harbor evals"
  gcloud billing projects link "$project" --billing-account "$billing"
  gcloud --project "$project" services enable compute.googleapis.com
  printf 'GCP_PROJECT=%s\n' "$project" > cloud.env
  echo "CPU quota (limit, in use), region ${ZONE%-*}:"
  gcloud --project "$project" compute regions describe "${ZONE%-*}" \
    --flatten quotas --format 'value(quotas.metric,quotas.limit,quotas.usage)' | grep -E '^(CPUS|E2_CPUS)\s'
  echo "CPU quota (limit, in use), all regions:"
  gcloud --project "$project" compute project-info describe \
    --flatten quotas --format 'value(quotas.metric,quotas.limit,quotas.usage)' | grep -E '^CPUS_ALL_REGIONS\s'
}

run() {
  [[ -f .env ]] || die "Missing .env: copy .env.example to .env and add your key."
  [[ -z "${CODEX_AUTH_JSON:-}" || -f "${CODEX_AUTH_JSON:-}" ]] || die "CODEX_AUTH_JSON is not a file: $CODEX_AUTH_JSON"
  local vm args codex_env=""
  vm="bb-$(date +%Y%m%d-%H%M%S)"
  gc compute instances create "$vm" --zone "$ZONE" --machine-type "$MACHINE" \
    --image-family ubuntu-2404-lts-amd64 --image-project ubuntu-os-cloud \
    --boot-disk-size "${DISK_GB}GB" --boot-disk-type pd-balanced \
    --max-run-duration "$MAX_RUN" --instance-termination-action STOP \
    --metadata-from-file startup-script=vm_setup.sh --labels purpose=harbor-eval
  echo "$vm" >> "$STATE"
  # Until the job has started, stop the VM if anything fails or is interrupted.
  SETUP_VM=$vm
  trap 'echo "Setup did not finish; stopping $SETUP_VM." >&2
        gc compute instances stop "$SETUP_VM" --zone "$ZONE" --async' EXIT
  wait_ready "$vm"
  gc compute scp --zone "$ZONE" --quiet run.sh collect.py requirements.txt .env "$vm":/tmp/
  on_vm "$vm" "sudo install -m 755 /tmp/run.sh $REMOTE/ \
    && sudo install -m 644 /tmp/collect.py /tmp/requirements.txt $REMOTE/ \
    && sudo install -m 600 /tmp/.env $REMOTE/.env \
    && rm -f /tmp/run.sh /tmp/collect.py /tmp/requirements.txt /tmp/.env \
    && sudo python3 -m venv $REMOTE/.venv \
    && sudo $REMOTE/.venv/bin/pip install -q -r $REMOTE/requirements.txt"
  # Optional Codex login file, readable by root only like .env.
  if [[ -n "${CODEX_AUTH_JSON:-}" ]]; then
    gc compute scp --zone "$ZONE" --quiet "$CODEX_AUTH_JSON" "$vm":/tmp/codex-auth.json
    on_vm "$vm" "sudo install -m 600 /tmp/codex-auth.json $REMOTE/codex-auth.json && rm -f /tmp/codex-auth.json"
    codex_env="--setenv CODEX_AUTH_JSON_PATH=$REMOTE/codex-auth.json"
  fi
  # A transient systemd unit keeps the job alive after SSH disconnects and
  # shuts the VM down when run.sh exits, whether it succeeded or not.
  args=$(printf '%q ' "$@")
  on_vm "$vm" "sudo systemd-run --unit harbor-eval --working-directory $REMOTE \
    --setenv HARBOR_JOBS_DIR=$REMOTE_JOBS $codex_env \
    -p StandardOutput=append:$REMOTE/run.log -p StandardError=append:$REMOTE/run.log \
    -p 'ExecStopPost=/usr/sbin/shutdown -h +2' \
    /bin/bash $REMOTE/run.sh $args"
  trap - EXIT
  echo "Started on $vm. Monitor with ./cloud.sh status, logs or view; afterwards ./cloud.sh fetch."
}

status() {
  local vm state
  vm=$(pick_vm "${1:-}")
  state=$(vm_state "$vm")
  echo "$vm: $state"
  if [[ "$state" != RUNNING ]]; then
    echo "The job has ended (or hit MAX_RUN). Next: ./cloud.sh fetch $vm"
    return
  fi
  on_vm "$vm" "echo \"job: \$(systemctl is-active harbor-eval)\"; \
    echo \"trials started: \$(ls -d $REMOTE_JOBS/*/*/ 2>/dev/null | wc -l)\"; \
    echo \"trials finished: \$(ls $REMOTE_JOBS/*/*/result.json 2>/dev/null | wc -l)\"; \
    sudo $REMOTE/.venv/bin/python $REMOTE/collect.py | tail -n 5"
}

fetch() {
  local vm tgz remote_files tar_files
  vm=$(pick_vm "${1:-}")
  if [[ "$(vm_state "$vm")" != RUNNING ]]; then
    gc compute instances start "$vm" --zone "$ZONE"
    # Stop it again even if the copy fails, so it is not billed until MAX_RUN.
    FETCH_VM=$vm
    trap 'gc compute instances stop "$FETCH_VM" --zone "$ZONE" --async' EXIT
    wait_ready "$vm"
  fi
  local active=0
  if on_vm "$vm" "systemctl is-active --quiet harbor-eval"; then
    active=1
    echo "The job is still running; copying what has finished so far."
  fi
  on_vm "$vm" "sudo tar -C $REMOTE_JOBS -czf /tmp/jobs.tgz . && sudo chmod 644 /tmp/jobs.tgz"
  remote_files=$(on_vm "$vm" "sudo find $REMOTE_JOBS -type f | wc -l" | tr -d '[:space:]')
  # gcloud scp reads "host:path", so the local copy must avoid this repo's path.
  mkdir -p "$LOCAL_JOBS"
  tgz="$LOCAL_JOBS/.incoming-$vm.tgz"
  gc compute scp --zone "$ZONE" --quiet "$vm":/tmp/jobs.tgz "$tgz"
  tar_files=$(tar -tzf "$tgz" | grep -vc '/$' || true)
  tar -xzkf "$tgz" -C "$LOCAL_JOBS"  # -k never overwrites existing local files
  rm -f "$tgz"
  echo "Copied $tar_files of $remote_files files from $vm into $LOCAL_JOBS."
  if [[ "$tar_files" == "$remote_files" && $active == 0 ]]; then
    touch "$LOCAL_JOBS/.fetched-$vm"
  fi
  .venv/bin/python collect.py
}

delete() {
  local vm force=0
  for arg in "$@"; do [[ "$arg" == --force ]] && force=1; done
  vm=$(pick_vm "$(printf '%s\n' "$@" | grep -vx -- --force | head -n 1)")
  if [[ ! -f "$LOCAL_JOBS/.fetched-$vm" && $force == 0 ]]; then
    die "No complete fetch of $vm yet. Run ./cloud.sh fetch $vm, or pass --force to discard its results."
  fi
  gc compute instances delete "$vm" --zone "$ZONE" --quiet
  grep -vx "$vm" "$STATE" > "$STATE.tmp" || true
  mv "$STATE.tmp" "$STATE"
}

command=${1:-}
shift || true
case "$command" in
  setup) setup "$@" ;;
  run) run "$@" ;;
  status) status "$@" ;;
  logs) on_vm "$(pick_vm "${1:-}")" "sudo tail -n 40 -f $REMOTE/run.log" ;;
  view)
    echo "Open http://127.0.0.1:8088 (Ctrl-C to stop)."
    gc compute ssh "$(pick_vm "${1:-}")" --zone "$ZONE" --quiet -- -L 8088:127.0.0.1:8088 \
      "sudo $REMOTE/.venv/bin/harbor view $REMOTE_JOBS --host 127.0.0.1 --port 8088" ;;
  fetch) fetch "$@" ;;
  stop) gc compute instances stop "$(pick_vm "${1:-}")" --zone "$ZONE" ;;
  delete) delete "$@" ;;
  list) gc compute instances list --filter 'labels.purpose=harbor-eval' \
          --format 'table(name,zone.basename(),machineType.basename(),status,creationTimestamp)' ;;
  ssh) gc compute ssh "$(pick_vm "${1:-}")" --zone "$ZONE" ;;
  *) sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
