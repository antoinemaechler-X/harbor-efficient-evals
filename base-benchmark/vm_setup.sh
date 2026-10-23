#!/bin/bash
# Startup script for the evaluation VM (runs as root on every boot): starts an
# idle watchdog, then installs Docker once. cloud.sh installs Harbor after
# copying requirements.txt.
set -euo pipefail

# Power off after 30 minutes without a running harbor-eval job, for example if
# the job never started, or after a fetch or an SSH session is left open.
if ! systemctl is-active --quiet idle-watchdog; then
  systemd-run --unit idle-watchdog /bin/bash -c '
    idle=0
    while sleep 60; do
      if systemctl is-active --quiet harbor-eval; then idle=0; else idle=$((idle + 1)); fi
      if [ "$idle" -ge 30 ]; then /usr/sbin/shutdown -h now; fi
    done'
fi

if [[ -f /var/lib/harbor-vm-ready ]]; then exit 0; fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl python3-venv
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
. /etc/os-release
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $VERSION_CODENAME stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
mkdir -p /opt/base-benchmark /opt/harbor-jobs
touch /var/lib/harbor-vm-ready
