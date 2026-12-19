#!/usr/bin/env bash
# A bootstrap compiler sees the pinned source checkout, private tmp and one output directory only.
set -euo pipefail
top=$(realpath ..)
dir=$(realpath build/stage2)
[[ $top =~ ^/tmp/rattle-public-stage2\.[A-Za-z0-9]{8}$ && ! -e $top/.git ]]
[[ $dir == "$top/rattle/build/stage2" && -d $dir && ! -L build/stage2 ]]
sudo -n bwrap --unshare-all --unshare-user --uid 65534 --gid 65534 --cap-drop ALL \
  --die-with-parent --clearenv --setenv LC_ALL C --setenv HOME /tmp \
  --ro-bind "$top" /src --bind "$dir" /src/rattle/build/stage2 \
  --tmpfs /tmp --dev /dev --chdir /src/rattle "$@" </dev/null

# UID 65534 can differ from the runner's file owner. Host-side steps only
# accept one plain one-link output at the exact requested Stage 2 path.
if [[ $1 == build/stage1/bootstrap ]]; then
  out=
  for ((i=2; i<$#; i++)); do
    if [[ ${!i} == --output ]]; then i=$((i+1)); out=${!i}; break; fi
  done
  [[ $out =~ ^build/stage2/[A-Za-z0-9_][A-Za-z0-9_.-]*$ ]]
  [[ -f $out && ! -L $out && $(stat -c %h "$out") == 1 ]]
  sudo -n chown --no-dereference "$(id -u):$(id -g)" -- "$out"
  chmod u+rw "$out"
fi
