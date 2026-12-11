#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get -qq update
apt-get -qq install -y docker.io docker-compose-v2 python3-venv git ca-certificates > /dev/null
systemctl start docker
python3 -m venv /opt/harbor-uv
/opt/harbor-uv/bin/pip -q install uv
/opt/harbor-uv/bin/uv run --locked --extra live python worker.py
