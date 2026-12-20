#!/usr/bin/env bash
# Local Multipass only. No cloud API, no SSH agent forwarding and no host mounts.
set -euo pipefail
cd "$(dirname "$0")"
name=rattle-recheck
command -v multipass >/dev/null
if multipass info "$name" >/dev/null 2>&1; then
  echo 'Guest already exists. Inspect its results and use the resume instructions.' >&2
  exit 2
fi
multipass launch 24.04 --name "$name" --cpus 12 --memory 64G --disk 180G --timeout 1200
multipass exec "$name" -- mkdir -p /home/ubuntu/runner
multipass transfer preflight.py proof.sh tests.sh guest.sh "$name":/home/ubuntu/runner/
if [[ -n ${1:-} ]]; then
  multipass transfer "$1" "$name":/home/ubuntu/17356074679.zip
fi
result=0
multipass exec "$name" -- bash /home/ubuntu/runner/guest.sh || result=1
if multipass exec "$name" -- test -s /home/ubuntu/rattle-vm/results/bootstrap.sha256; then
  multipass exec "$name" -- bash /home/ubuntu/runner/proof.sh tests || result=1
else
  result=1
fi
exit "$result"
