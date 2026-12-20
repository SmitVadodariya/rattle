#!/usr/bin/env bash
# Run only inside a new, dedicated Ubuntu 24.04 guest.
set -euo pipefail
cd "$(dirname "$0")"
bash proof.sh preflight
sudo apt-get update
sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y \
  build-essential git curl ca-certificates rustup unzip zip python3 time util-linux \
  pkg-config libssl-dev musl-tools gawk rsync patch file
sudo -k
exec bash proof.sh start
