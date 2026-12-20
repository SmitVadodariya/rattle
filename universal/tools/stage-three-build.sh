#!/usr/bin/env bash
# Run only the pinned ordinary Stage 3 compiler-build schedule.
set -Eeuo pipefail
trap 'rc=$?; printf "stage3 error: phase=%s line=%s status=%s command=%q\n" "${phase:-unset}" "$LINENO" "$rc" "$BASH_COMMAND" >&2; exit "$rc"' ERR
phase=$1 salvage=
if [[ $phase == salvage ]]; then salvage=1; phase=$2; fi
case "$phase" in core|body-1|body-2|body-3|opt-1|opt-2|opt-3|link) ;; *) exit 2 ;; esac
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

if [[ $phase == core ]]; then
  python3 "$tool" restore-inputs . "$RUNNER_TEMP/stage2-validated.outer.zip" "$RUNNER_TEMP/generated-rt.outer.zip"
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
stage3_body() {
  local pkg b
  for pkg; do
    printf '%s Stage 3 bodies: %s\n' "$(date -u +%FT%TZ)" "$pkg"
    (
      source_step "$compiler" "$stage3" "$pkg" bodies &
      b=$!
      trap 'kill "$b" 2>/dev/null || true; wait "$b" 2>/dev/null || true' EXIT
      source_step "$compiler" "$stage3" "$pkg" interface
      source_step "$compiler" "$stage3" "$pkg" codegen-interface
      wait "$b"
      trap - EXIT
    )
    printf '%s\n' "$pkg" >> "$ledger"
  done
}
stage3_opt() {
  local pkg
  for pkg; do
    printf '%s Stage 3 dev optimize: %s\n' "$(date -u +%FT%TZ)" "$pkg"
    optimize_crate "$compiler" "$stage3" "$pkg"
    printf '%s\n' "$pkg" >> "$ledger"
  done
}
store_files() {
  local label=$1
  shift
  python3 "$tool" pack "$stage3" "$transport/$label.zip" "$label" "$@"
  printf 'digest=%s\n' "$(sha256sum "$transport/$label.zip" | cut -d ' ' -f 1)" >> "$GITHUB_OUTPUT"
}
activate() {
  local root=$1 label=$2 digest=$3
  shift 3
  python3 "$tool" restore "$root" "$transport/$label.zip" "$label" "$digest" "$@"
}
case "$phase" in
  core)   begin=0; end=1; kind=body ;;
  body-1) begin=1; end=70; kind=body; incoming=core ;;
  body-2) begin=70; end=140; kind=body; incoming=body-1 ;;
  body-3) begin=140; end=209; kind=body; incoming=body-2 ;;
  opt-1)  begin=0; end=70; kind=opt ;;
  opt-2)  begin=70; end=140; kind=opt ;;
  opt-3)  begin=140; end=209; kind=opt ;;
  link)   kind=link ;;
esac

if [[ $salvage ]]; then
  [[ $kind != link && $phase != core ]]
  test -s "$ledger" || exit 0
  mapfile -t completed < "$ledger"
  (( ${#completed[@]} <= end-begin ))
  for ((i=0; i<${#completed[@]}; i++)); do
    test "${completed[i]}" = "${all[begin+i]}"
  done
  if [[ $kind == body ]]; then
    total=$((begin+${#completed[@]}))
    mapfile -t keep < <(files_for body "${all[@]:0:total}")
  else
    mapfile -t keep < <(files_for opt "${completed[@]}")
  fi
  python3 "$tool" pack "$stage3" "$transport/$phase-partial.zip" "$phase-partial" "${keep[@]}"
  exit 0
fi

if [[ $kind == body ]]; then
  if [[ $phase != core ]]; then
    mapfile -t prior < <(files_for body "${all[@]:0:begin}")
    activate "$stage3" "$incoming" "$PRECEDING_DIGEST" "${prior[@]}"
  fi
  stage3_body "${all[@]:begin:end-begin}"
  mapfile -t body_output < <(files_for body "${all[@]:0:end}")
  if [[ $phase == core ]]; then
    for p in "${body_output[@]}"; do
      test -s "$stage3/$p"
      sha256sum "$stage3/$p"
    done
    echo 'Actual Stage 2 compiler built core bodies, interface and codegen-interface.'
  fi
  store_files "$phase" "${body_output[@]}"
  exit 0
fi
if [[ $kind == opt ]]; then
  mapfile -t all_bodies < <(files_for body "${all[@]}")
  activate "$stage3" body-3 "$PRECEDING_DIGEST" "${all_bodies[@]}"
  stage3_opt "${all[@]:begin:end-begin}"
  mapfile -t objects < <(files_for opt "${all[@]:begin:end-begin}")
  store_files "$phase" "${objects[@]}"
  exit 0
fi

bounds=(0 70 140 209)
digests=("$OPT1_DIGEST" "$OPT2_DIGEST" "$OPT3_DIGEST")
for ((i=0; i<3; i++)); do
  lo=${bounds[i]} hi=${bounds[i+1]}
  mapfile -t outputs < <(files_for opt "${all[@]:lo:hi-lo}")
  tmp=$(mktemp -d "$transport/link-slice-$i.XXXXXXXX")
  activate "$tmp" "opt-$((i+1))" "${digests[i]}" "${outputs[@]}"
  for item in "${outputs[@]}"; do
    test ! -e "$stage3/$item"
    mv -- "$tmp/$item" "$stage3/$item"
  done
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
