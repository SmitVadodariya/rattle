#!/usr/bin/env bash
# Run only the pinned ordinary Stage 3 compiler-build schedule.
set -Eeuo pipefail
trap 'rc=$?; printf "stage3 error: phase=%s line=%s status=%s command=%q\n" "${phase:-unset}" "$LINENO" "$rc" "$BASH_COMMAND" >&2; exit "$rc"' ERR
phase=$1 salvage=
if [[ $phase == salvage ]]; then salvage=1; phase=$2; fi
case "$phase" in seed|opt-1|opt-2|opt-3|opt-4|opt-5|opt-6|link) ;; *) exit 2 ;; esac
cd rattle
project=$PWD
upstream=3237c1496bb7566637d2bacf51c67d8c984d4e56
tool=$project/../universal/tools/stage-three-transport.py
transport=$RUNNER_TEMP/stage3-transfer
saved=$RUNNER_TEMP/stage3-public-tree
stage3=build/stage3
compiler=build/stage2/rattle
image=build/cargo/x86_64-unknown-linux-musl/release/image
test "$(git -C .. rev-parse HEAD)" = "$GITHUB_SHA"
git -C .. diff --no-ext-diff --exit-code "$upstream" -- antt rattle x86-model
grep -qw avx2 /proc/cpuinfo
mkdir -p "$transport"
free -h
df -h .

if [[ $phase == seed ]]; then
  python3 "$project/../universal/tools/rattle-resume-opt.py" . \
    "$RUNNER_TEMP/stage3-inputs.outer.zip" "$RUNNER_TEMP/stage3-body.outer.zip" "$transport"
fi
verify_inputs() {
  sha256sum --check <<'HASHES'
3afba12bb911d5190573d1c0f68495464d0339aaf7f8f4f2093ca90cd20c286c  build/stage2/rattle
9980da911864f150123f594c692a61f4950289f77c9c538c1fda1681ffd30e01  build/cargo/x86_64-unknown-linux-musl/release/image
2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5  build/compiler/backend/abi/tables/listings/src/lib.rt
180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61  build/compiler/proving/logic-hashes/src/lib.rt
0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2  build/compiler/cli/source-hash/src/lib.rt
HASHES
}
if [[ $salvage ]]; then
  test -s "$saved" || exit 0
  IFS= read -r staged < "$saved"
else
  verify_inputs
  staged=$(mktemp -d /tmp/rattle-public-stage3.XXXXXXXX)
  chmod 0755 "$staged"
  printf '%s\n' "$staged" > "$saved"
  git -C .. archive --format=tar "$upstream" rattle | tar -x --no-same-owner -C "$staged"
  test ! -e "$staged/.git"
  test ! -e "$staged/rattle/.git"
  for p in "$compiler" "$image" \
      build/compiler/backend/abi/tables/listings/src/lib.rt \
      build/compiler/proving/logic-hashes/src/lib.rt \
      build/compiler/cli/source-hash/src/lib.rt; do
    test -f "$p"
    test ! -L "$p"
    install -D -m 0444 "$p" "$staged/rattle/$p"
  done
  chmod 0555 "$staged/rattle/$compiler"
fi
[[ $staged =~ ^/tmp/rattle-public-stage3\.[A-Za-z0-9]{8}$ && -d $staged && ! -L $staged && -O $staged ]]
cd "$staged/rattle"
source bootstrap/steps.sh
verify_inputs
install -d -m 0777 "$stage3"

if [[ ! $salvage ]]; then
  export RUN_UNDER="bash $project/../universal/tools/stage-three-cage.sh"
  cat > "$RUNNER_TEMP/checkout-canary.c" <<'C'
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <sys/ioctl.h>
#include <net/if.h>
#include <unistd.h>
int main(void) {
    if (getuid()!=65534 || getgid()!=65534 || access("/src/rattle/bootstrap.sh",R_OK) ||
        !access("/src/rattle/bootstrap.sh",W_OK) || !access("/src/.git",F_OK) ||
        !access("/home/runner",F_OK) || getenv("GH_ARTIFACT_TOKEN") || getenv("GITHUB_TOKEN")) return 97;
    int fd=socket(AF_INET,SOCK_DGRAM,0);
    struct ifreq items[16];
    struct ifconf info={.ifc_len=sizeof(items),.ifc_req=items};
    if (fd<0 || ioctl(fd,SIOCGIFCONF,&info)) return 98;
    close(fd);
    for (int i=0;i<info.ifc_len/(int)sizeof(items[0]);i++)
        if (strcmp("lo",items[i].ifr_name)!=0) return 99;
    FILE *out=fopen("/src/rattle/build/stage3/cage.ok","wx");
    if (!out) return 100;
    return fclose(out);
}
C
  cc -Werror -Wall -static -o build/stage2/cage-canary "$RUNNER_TEMP/checkout-canary.c"
  chmod 0555 build/stage2/cage-canary
  $RUN_UNDER build/stage2/cage-canary
  test -f "$stage3/cage.ok"
  rm "$stage3/cage.ok"
  echo 'Actual sandbox checked: UID/GID 65534, isolated network, public read-only source, writable Stage 3 only.'
fi

crate_list=$(crates compiler/cli/rattle)
mapfile -t all <<< "$crate_list"
actual=$(printf '%s\n' "${all[@]}" | sha256sum | cut -d ' ' -f 1)
printf 'Stage 3 graph: %s crates, SHA-256 %s\n' "${#all[@]}" "$actual"
[[ ${#all[@]} == 209 && $actual == a1f3770a45eff1660c94515c87435c92daf84ee9232dee449a1c11f496b4edcc ]]
[[ ${all[0]} == library/core && ${all[208]} == compiler/cli/rattle ]]

ledger=$transport/$phase-completed.txt
prior_run=50557296684
prior_commit=c0ada5e1339318d50139a175193d14a516fb629c

files_for() {
  local kind=$1 pkg stem
  shift
  for pkg; do
    stem=$(name "$pkg")
    case "$kind" in
      body) printf '%s\n' "$stem.bodies" "$stem.interface" "$stem.codegen-interface" ;;
      opt) printf '%s\n' "$stem.object" ;;
      *) return 2 ;;
    esac
  done
}
ranges=(1 35 70 105 140 175 209)
save() {
  local label=$1
  shift
  python3 "$tool" pack "$stage3" "$transport/$label.zip" "$label" "$@"
  sha256sum "$transport/$label.zip" | cut -d ' ' -f 1 > "$transport/$label.sha256"
}
restore_bodies() {
  local pin=$1
  mapfile -t bodies < <(files_for body "${all[@]}")
  env GITHUB_RUN_ID="$prior_run" GITHUB_SHA="$prior_commit" python3 "$tool" \
    restore "$stage3" "$transport/body-3.zip" body-3 "$pin" "${bodies[@]}"
}
if [[ $phase == seed ]]; then
  pin=$(sha256sum "$transport/body-3.zip" | cut -d ' ' -f 1)
  restore_bodies "$pin"
  echo 'Real optimizer gate: pinned library/core bodies -> core.object, no body compilation.'
  optimize_crate "$compiler" "$stage3" "${all[0]}"
  test -s "$stage3/core.object"
  sha256sum "$stage3/core.object"
  save seed-core core.object
  echo 'Real pinned Core optimization passed and has a dedicated immutable checkpoint.'
  exit 0
fi

if [[ $phase == opt-* ]]; then
  shard=${phase#opt-}
  lo=${ranges[shard-1]} hi=${ranges[shard]}
  if [[ $salvage ]]; then
    test -s "$ledger" || exit 0
    mapfile -t done_items < "$ledger"
    (( ${#done_items[@]} <= hi-lo ))
    for ((i=0;i<${#done_items[@]};i++)); do
      test "${done_items[i]}" = "${all[lo+i]}"
    done
    mapfile -t prefix < <(files_for opt "${done_items[@]}")
    save "$phase-partial" "${prefix[@]}"
    exit 0
  fi
  restore_bodies "$BODY_DIGEST"
  for pkg in "${all[@]:lo:hi-lo}"; do
    printf '[%s] resumed dev optimization %s: %s\n' "$(date -u +%FT%TZ)" "$phase" "$pkg"
    optimize_crate "$compiler" "$stage3" "$pkg"
    test -s "$stage3/$(name "$pkg").object"
    printf '%s\n' "$pkg" >> "$ledger"
  done
  mapfile -t objects < <(files_for opt "${all[@]:lo:hi-lo}")
  save "$phase" "${objects[@]}"
  exit 0
fi

restore_objects() {
  local part=$1 pin tmp p
  shift
  [[ -f $transport/$part.sha256 && ! -L $transport/$part.sha256 ]]
  [[ $(wc -c < "$transport/$part.sha256") == 65 ]]
  IFS= read -r pin < "$transport/$part.sha256"
  [[ $pin =~ ^[0-9a-f]{64}$ ]]
  tmp=$(mktemp -d "$transport/link-objects.XXXXXXXX")
  python3 "$tool" restore "$tmp" "$transport/$part.zip" "$part" "$pin" "$@"
  for p; do
    test ! -e "$stage3/$p"
    mv -- "$tmp/$p" "$stage3/$p"
  done
}
restore_objects seed-core core.object
for ((i=1;i<=6;i++)); do
  lo=${ranges[i-1]} hi=${ranges[i]}
  mapfile -t outputs < <(files_for opt "${all[@]:lo:hi-lo}")
  restore_objects "opt-$i" "${outputs[@]}"
done
count=$(find "$stage3" -maxdepth 1 -type f -name '*.object' -printf . | wc -c)
[[ $count == 209 ]]
link "$compiler" "$stage3" rattle --image "$image"
test ! -L "$stage3/rattle"
readelf -h "$stage3/rattle" | tee "$RUNNER_TEMP/stage3-elf-header"
grep -E 'Machine: +Advanced Micro Devices X86-64' "$RUNNER_TEMP/stage3-elf-header"
if readelf -l "$stage3/rattle" | grep -F 'INTERP'; then exit 1; fi
mkdir -p "$transport/quarantine"
install -m 0444 "$stage3/rattle" "$transport/quarantine/rattle-stage3.elf.unvalidated"
(cd "$transport/quarantine" && sha256sum rattle-stage3.elf.unvalidated > stage3-linked-unvalidated-sha256.txt)
if (ulimit -f 2048; timeout 45s $RUN_UNDER "$stage3/rattle") > "$transport/stdout" 2> "$transport/stderr"; then
  rc=0
else
  rc=$?
fi
printf 'Stage 3 CLI smoke: status=%s stdout_bytes=%s stderr_bytes=%s\n' "$rc" "$(wc -c < "$transport/stdout")" "$(wc -c < "$transport/stderr")"
if [[ $rc != 1 ]] || [[ -s $transport/stdout ]] ||
   ! grep -Fx 'usage: rattle STEP --crate-name NAME --output FILE [OPTION]... INPUT...' "$transport/stderr"; then
  python3 -c 'import sys; from pathlib import Path
for p in sys.argv[1:]:
    with Path(p).open("rb") as f:
        print(Path(p).name, ascii(f.read(512)))' "$transport/stdout" "$transport/stderr"
  exit 1
fi
install -m 0555 "$stage3/rattle" "$transport/rattle-stage3"
install -m 0555 "$image" "$transport/antt-musl-image"
(cd "$transport" && sha256sum rattle-stage3 antt-musl-image | tee stage3-sha256.txt)
echo 'Stage 3 dev compiler linked and CLI smoke passed. No O3, fixed point, or per-program proof was checked.'
