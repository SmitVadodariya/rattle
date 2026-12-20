#!/usr/bin/env bash
# Bounded Stage 5 upstream O3 optimization, 20 disjoint non-core partitions.
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 2 && $1 =~ ^(opt|salvage|link)$ && $2 =~ ^(0|[1-9]|1[0-9]|20)$ ]]
mode=$1 shard=$2
if [[ $mode == link ]]; then [[ $shard == 0 ]]; else [[ $shard != 0 ]]; fi
repo=$(git rev-parse --show-toplevel)
up=3237c1496bb7566637d2bacf51c67d8c984d4e56
profile=compiler/cli/rattle/profile.txt
profile_blob=33d19492cf94c11a4199ea39f040b4af940b62f2
tool=$repo/universal/tools/stage-three-transport.py
receipt=$RUNNER_TEMP/stage5-optimized
saved=$RUNNER_TEMP/stage5-opt-$shard-staging
ledger=$receipt/opt-$shard-finished
install -d -m 0700 "$receipt"
[[ $(git -C "$repo" rev-parse HEAD) == "$GITHUB_SHA" ]]
git -C "$repo" diff --no-ext-diff --exit-code "$up" -- antt rattle x86-model
grep -qw avx2 /proc/cpuinfo

if [[ $mode == salvage ]]; then
  [[ -s $saved && -s $ledger ]] || exit 0
  IFS= read -r top <"$saved"
else
  top=$(mktemp -d /tmp/rattle-public-stage3.XXXXXXXX)
  chmod 0755 "$top"
  git -C "$repo" archive --format=tar "$up" rattle | tar -x --no-same-owner -C "$top"
  [[ ! -e $top/.git && ! -e $top/rattle/.git ]]
  install -d -m 0755 "$top/rattle/build" "$top/rattle/build/validated-input"
  install -d -m 0777 "$top/rattle/build/stage3"
  python3 "$repo/universal/tools/stage-five-anchor.py" \
    "$RUNNER_TEMP/stage4-accepted.zip" "$top/rattle/build/validated-input"
  printf '%s\n' "$top" >"$saved"
fi
[[ $top =~ ^/tmp/rattle-public-stage3\.[A-Za-z0-9]{8}$ && -d $top && ! -L $top && -O $top ]]
cd "$top/rattle"
source bootstrap/steps.sh
stage=build/stage3
compiler=build/validated-input/rattle-stage4
image=build/validated-input/antt-musl-image
export RUN_UNDER="bash $repo/universal/tools/stage-three-cage.sh"
[[ $(git hash-object "$profile") == "$profile_blob" ]]
crate_list=$(crates compiler/cli/rattle)
mapfile -t all <<<"$crate_list"
actual=$(printf '%s\n' "${all[@]}" | sha256sum | cut -d ' ' -f1)
[[ ${#all[@]} == 209 && $actual == a1f3770a45eff1660c94515c87435c92daf84ee9232dee449a1c11f496b4edcc ]]
[[ ${all[0]} == library/core && ${all[208]} == compiler/cli/rattle ]]
files_for() {
  local kind=$1 pkg s; shift
  for pkg; do
    s=$(name "$pkg")
    if [[ $kind == bodies ]]; then printf '%s\n' "$s.bodies" "$s.interface" "$s.codegen-interface"
    else printf '%s\n' "$s.object"; fi
  done
}
verify_path() { [[ -f $1 && ! -L $1 && -s $1 && $(stat -c %h "$1") == 1 ]]; }
seal() {
  local tag=$1; shift
  mapfile -t outputs < <(files_for object "$@")
  for q in "${outputs[@]}"; do verify_path "$stage/$q"; done
  python3 "$tool" pack "$stage" "$receipt/$tag.zip" "$tag" "${outputs[@]}"
  sha256sum "$receipt/$tag.zip" | cut -d' ' -f1 >"$receipt/$tag.sha256"
}
if [[ $mode != link ]]; then
  first=$((1+(shard-1)*208/20))
  stop=$((1+shard*208/20))
  if [[ $mode == salvage ]]; then
    mapfile -t done_crates <"$ledger"
    [[ ${#done_crates[@]} -le $((stop-first)) ]]
    for ((i=0;i<${#done_crates[@]};i++)); do [[ ${done_crates[i]} == "${all[first+i]}" ]]; done
    seal "opt-$shard-partial" "${done_crates[@]}"
    exit 0
  fi
  mapfile -t required < <(files_for bodies "${all[@]}")
  python3 "$repo/universal/tools/stage-five-previous.py" "$RUNNER_TEMP/stage5-bodies.zip" \
    "$receipt/verified-previous.zip" "$stage" "$tool" "${required[@]}"
  printf 'Stage 5 O3 independent shard %s: indices %s to %s\n' "$shard" "$first" "$((stop-1))"
  for ((i=first;i<stop;i++)); do
    pkg=${all[i]}
    printf '%s Stage 5 O3: %s\n' "$(date -u +%FT%TZ)" "$pkg"
    optimize_crate "$compiler" "$stage" "$pkg" -O3 --profile "$profile"
    verify_path "$stage/$(name "$pkg").object"
    printf '%s\n' "$pkg" >>"$ledger"
  done
  seal "opt-$shard" "${all[@]:first:stop-first}"
  exit 0
fi

# No bodies or dev objects are carried into the full link.
core=$(mktemp -d "$receipt/core.XXXXXXXX")
python3 "$repo/universal/tools/stage-five-core-input.py" core "$RUNNER_TEMP/stage5-core.zip" "$core"
install -m 0444 "$core/core.object" "$stage/core.object"
shards=$RUNNER_TEMP/stage5-all-shards
[[ -d $shards && ! -L $shards ]]
mapfile -t kit < <(find "$shards" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort)
[[ ${#kit[@]} == 40 ]]
for ((sid=1;sid<=20;sid++)); do
  lo=$((1+(sid-1)*208/20))
  hi=$((1+sid*208/20))
  mapfile -t expected < <(files_for object "${all[@]:lo:hi-lo}")
  pinfile=$shards/opt-$sid.sha256
  verify_path "$pinfile"; [[ $(wc -c <"$pinfile") == 65 ]]
  IFS= read -r pin <"$pinfile"
  [[ $pin =~ ^[0-9a-f]{64}$ ]]
  tmp=$(mktemp -d "$receipt/shard-$sid.XXXXXXXX")
  python3 "$tool" restore "$tmp" "$shards/opt-$sid.zip" "opt-$sid" "$pin" "${expected[@]}"
  for o in "${expected[@]}"; do
    verify_path "$tmp/$o"; [[ ! -e $stage/$o ]]
    install -m 0444 "$tmp/$o" "$stage/$o"
  done
done
mapfile -t whole < <(files_for object "${all[@]}")
[[ ${#whole[@]} == 209 && $(find "$stage" -maxdepth 1 -type f -name '*.object' -printf . | wc -c) == 209 ]]
for o in "${whole[@]}"; do verify_path "$stage/$o"; done
(cd "$stage" && sha256sum "${whole[@]}") >"$receipt/link-inputs.sha256"
step "$compiler" "$stage" rattle link --unproved --image "$image" "$stage"/*.object
verify_path "$stage/rattle.link"
python3 "$repo/universal/tools/stage-five-tree.py" "$stage" build/validated-input "$RUNNER_TEMP" "$receipt" "${whole[@]}"
install -m 0555 "$stage/rattle.link" "$stage/rattle-stage5"
readelf -h "$stage/rattle-stage5" | tee "$receipt/elf-header.txt"
grep -Eq 'Machine:.*X86-64' "$receipt/elf-header.txt"
readelf -l "$stage/rattle-stage5" >"$receipt/elf-program-headers.txt"
! grep -F INTERP "$receipt/elf-program-headers.txt"
rc=0
(ulimit -f 2048; timeout --kill-after=5s 45s $RUN_UNDER "$stage/rattle-stage5") \
  >"$receipt/cli.stdout" 2>"$receipt/cli.stderr" || rc=$?
printf 'Stage 5 CLI status=%s stdout=%s stderr=%s\n' "$rc" "$(wc -c <"$receipt/cli.stdout")" "$(wc -c <"$receipt/cli.stderr")"
[[ $rc == 1 && ! -s $receipt/cli.stdout ]]
grep -Fx 'usage: rattle STEP --crate-name NAME --output FILE [OPTION]... INPUT...' "$receipt/cli.stderr"

# Treat behavioral validation as a distinct gate. Keep each ELF the only mounted file.
programs=$(mktemp -d /tmp/rattle-stage5-functional.XXXXXXXX)
chmod 0711 "$programs"
mkdir "$receipt/functional"
install -m 0444 "$core/core.interface" "$core/core.codegen-interface" "$stage"
printf 'fixture\texpected_exit\tobserved_exit\tstdout_bytes\tstderr_bytes\n' >"$receipt/functional/results.tsv"
for fixture in alias unit; do
  case "$fixture" in
    alias) want=cb4b3a4d23843f121cf3830d23f0e2d4741e16a2; expected=7 ;;
    unit) want=451105cfc2ee70a9893e1f48528f733f87756686; expected=0 ;;
  esac
  [[ $(git hash-object "tests/main/$fixture.rt") == "$want" ]]
  step "$stage/rattle-stage5" "$stage" "$fixture" object --baseline \
    --interface "$stage/core.interface" --codegen-interface "$stage/core.codegen-interface" "tests/main/$fixture.rt"
  verify_path "$stage/$fixture.object"
  step "$stage/rattle-stage5" "$stage" "$fixture" link --unproved "$stage/core.object" "$stage/$fixture.object"
  verify_path "$stage/$fixture.link"
  install -m 0555 "$stage/$fixture.link" "$programs/$fixture.elf"
  install -m 0555 "$stage/$fixture.link" "$receipt/functional/$fixture.elf"
  cmp -- "$programs/$fixture.elf" "$receipt/functional/$fixture.elf"
  rc=0
  timeout --kill-after=5s 45s sudo -n bwrap --unshare-all --unshare-user \
    --uid 65534 --gid 65534 --cap-drop ALL --die-with-parent --clearenv \
    --setenv LC_ALL C --setenv HOME /tmp --tmpfs /tmp --dev /dev \
    --ro-bind "$programs/$fixture.elf" /app --chdir /tmp /app </dev/null \
    >"$receipt/functional/$fixture.stdout" 2>"$receipt/functional/$fixture.stderr" || rc=$?
  printf '%s\t%d\t%d\t%d\t%d\n' "$fixture" "$expected" "$rc" \
    "$(wc -c <"$receipt/functional/$fixture.stdout")" "$(wc -c <"$receipt/functional/$fixture.stderr")" | tee -a "$receipt/functional/results.tsv"
  [[ $rc == "$expected" && ! -s $receipt/functional/$fixture.stdout && ! -s $receipt/functional/$fixture.stderr ]]
done
install -m 0555 "$stage/rattle-stage5" "$receipt/rattle-stage5"
install -m 0444 "$image" "$receipt/antt-musl-image"
(cd "$receipt" && sha256sum rattle-stage5 antt-musl-image | tee stage5-sha256.txt)
echo 'Stage 5 compiler, full bootstrap product tree and native programs verified. No theorem on the final compiler.'
