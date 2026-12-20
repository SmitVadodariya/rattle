#!/usr/bin/env bash
# Generate only Stage 5 compiler bodies; O3 consumes the final sealed prefix.
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 2 && $1 =~ ^[1-3]$ && $2 =~ ^(build|salvage)$ ]]
part=$1 mode=$2
up=3237c1496bb7566637d2bacf51c67d8c984d4e56
repo=$(git rev-parse --show-toplevel)
tool=$repo/universal/tools/stage-three-transport.py
label=stage5-body-$part
receipt=$RUNNER_TEMP/stage5-body-checkpoints
saved=$RUNNER_TEMP/stage5-body-$part-root
ledger=$receipt/$label-completed.tsv
[[ $(git -C "$repo" rev-parse HEAD) == "$GITHUB_SHA" ]]
git -C "$repo" diff --no-ext-diff --exit-code "$up" -- antt rattle x86-model
grep -qw avx2 /proc/cpuinfo
install -d -m 0700 "$receipt"

if [[ $mode == build ]]; then
  top=$(mktemp -d /tmp/rattle-public-stage3.XXXXXXXX)
  chmod 0755 "$top"
  git -C "$repo" archive --format=tar "$up" rattle | tar -x --no-same-owner -C "$top"
  [[ ! -e $top/.git && ! -e $top/rattle/.git ]]
  install -d -m 0755 "$top/rattle/build" "$top/rattle/build/validated-input"
  install -d -m 0777 "$top/rattle/build/stage3"
  python3 "$repo/universal/tools/stage-five-anchor.py" \
    "$RUNNER_TEMP/stage4-accepted.zip" "$top/rattle/build/validated-input"
  python3 "$repo/universal/tools/stage-four-inputs.py" generated \
    "$RUNNER_TEMP/stage3-generated.zip" "$top/rattle/build"
  printf '%s\n' "$top" >"$saved"
else
  [[ -s $saved && -s $ledger ]] || exit 0
  IFS= read -r top <"$saved"
fi
[[ $top =~ ^/tmp/rattle-public-stage3\.[A-Za-z0-9]{8}$ && -d $top && ! -L $top && -O $top ]]
cd "$top/rattle"
source bootstrap/steps.sh
compiler=build/validated-input/rattle-stage4
stage=build/stage3
export RUN_UNDER="bash $repo/universal/tools/stage-three-cage.sh"
crate_list=$(crates compiler/cli/rattle)
mapfile -t all <<<"$crate_list"
actual=$(printf '%s\n' "${all[@]}" | sha256sum | cut -d ' ' -f1)
[[ ${#all[@]} == 209 && $actual == a1f3770a45eff1660c94515c87435c92daf84ee9232dee449a1c11f496b4edcc ]]
[[ ${all[0]} == library/core && ${all[208]} == compiler/cli/rattle ]]
case "$part" in
  1) begin=1; stop=70 ;;
  2) begin=70; stop=140 ;;
  3) begin=140; stop=209 ;;
esac
printf 'Stage 5 body %s covers dependency-order indices %s..%s of 208 after the accepted core.\n' "$part" "$begin" "$((stop-1))"
files_for() {
  local pkg stem
  for pkg; do
    stem=$(name "$pkg")
    printf '%s\n' "$stem.bodies" "$stem.interface" "$stem.codegen-interface"
  done
}
verify_path() { [[ -f $1 && ! -L $1 && -s $1 && $(stat -c %h "$1") == 1 ]]; }
seal() {
  local end=$1 kind=$2
  mapfile -t paths < <(files_for "${all[@]:0:end}")
  [[ ${#paths[@]} == $((3*end)) ]]
  for name_path in "${paths[@]}"; do verify_path "$stage/$name_path"; done
  python3 "$tool" pack "$stage" "$receipt/$kind.zip" "$kind" "${paths[@]}"
  sha256sum "$receipt/$kind.zip"
}
if [[ $mode == salvage ]]; then
  mapfile -t completed <"$ledger"
  [[ ${#completed[@]} -le $((stop-begin)) ]]
  for ((i=0;i<${#completed[@]};i++)); do
    [[ ${completed[i]} == "${all[begin+i]}" ]]
  done
  seal "$((begin+${#completed[@]}))" "$label-partial"
  exit 0
fi
if [[ $part == 1 ]]; then
  python3 "$repo/universal/tools/stage-five-core-input.py" core "$RUNNER_TEMP/stage5-core.zip" "$stage"
else
  prev=stage5-body-$((part-1))
  mapfile -t required < <(files_for "${all[@]:0:begin}")
  python3 "$tool" restore "$stage" "$RUNNER_TEMP/stage5-previous/$prev.zip" \
    "$prev" "$PRECEDING_DIGEST" "${required[@]}"
fi
# These three files must remain the exact independently accepted Stage 5 core.
(cd "$stage" && sha256sum --check <<'SUM'
0b3afc83d3168663c1900fc3a91344b5caf3eec4e33765a45cf63d55134c7582  core.bodies
92d491b809f5edd1659909b0862469c425d34cd38e239e80346180b1e60fb72f  core.interface
8b9f12f552273e20905a72d6a8b59c8858a3cc97ea36010cb239e3426e61c99b  core.codegen-interface
SUM
)
for ((i=begin;i<stop;i++)); do
  pkg=${all[i]}
  echo "Stage 5 bodies [$i/208]: $pkg"
  (
    source_step "$compiler" "$stage" "$pkg" bodies &
    pid=$!
    trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
    source_step "$compiler" "$stage" "$pkg" interface
    source_step "$compiler" "$stage" "$pkg" codegen-interface
    wait "$pid"
    trap - EXIT
  )
  mapfile -t outputs < <(files_for "$pkg")
  for path in "${outputs[@]}"; do verify_path "$stage/$path"; done
  printf '%s\n' "$pkg" >>"$ledger"
done
if [[ $part == 3 ]]; then
  # A separate process validates the immutable Stage 4 oracle. It is never
  # visible to the compiler and cannot supply a Stage 5 output.
  oracle=$(mktemp -d "$RUNNER_TEMP/reference-bodies.XXXXXXXX")
  mapfile -t reference_names < <(files_for "${all[@]}")
  [[ ${#reference_names[@]} == 627 ]]
  STAGE4_BODY_RUN=50600051245 \
  STAGE4_BODY_COMMIT=4e827ea605b899e395b3c0defc0ac006dd9f0398 \
  STAGE4_BODY_OUTER=9aa1f485bcde35c70a3c15f2fe4bd6e594f4992421d54e0505cee29c5302dc07 \
  STAGE4_BODY_INNER=7c7b5519b74704a0cc64ad1b88fab03dc476b6ce88a4d373c15eb9cbc6f14067 \
  STAGE4_BODY_BYTES=40881133 \
    python3 "$repo/universal/tools/stage-four-previous.py" "$RUNNER_TEMP/stage4-body-reference.zip" \
      "$RUNNER_TEMP/stage4-body-reference-inner.zip" "$oracle" "$tool" "${reference_names[@]}"
  for rel in "${reference_names[@]}"; do cmp -- "$stage/$rel" "$oracle/$rel"; done
  echo '627 Stage 5 bodies and interfaces match their Stage 4 counterparts byte for byte.'
fi
seal "$stop" "$label"
printf 'sha256=%s\n' "$(sha256sum "$receipt/$label.zip" | cut -d ' ' -f1)" >>"$GITHUB_OUTPUT"
