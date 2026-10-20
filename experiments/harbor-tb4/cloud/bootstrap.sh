#!/bin/bash
set -euo pipefail
if [ -f /opt/harbor-evals/bootstrap-ready ]; then exit 0; fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl python3 python3-venv git rsync
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
. /etc/os-release
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $VERSION_CODENAME stable" > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
python3 -m venv /opt/harbor-runtime
/opt/harbor-runtime/bin/pip install 'harbor==0.24.0'
ln -sf /opt/harbor-runtime/bin/harbor /usr/local/bin/harbor
mkdir -p /opt/harbor-evals/results /etc/harbor
chmod 700 /etc/harbor
touch /opt/harbor-evals/bootstrap-ready
