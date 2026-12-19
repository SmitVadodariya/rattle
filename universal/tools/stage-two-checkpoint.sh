#!/usr/bin/env bash
# Stage only the pinned public source tree under /tmp for the compiler.
set -euo pipefail
phase=$1
salvage=
if [[ $phase == salvage ]]; then salvage=1; phase=$2; fi
case "$phase" in preflight|part-one|part-two|link) ;; *) exit 2 ;; esac
cd rattle
project=$PWD
upstream=3237c1496bb7566637d2bacf51c67d8c984d4e56
tool=$project/../universal/tools/stage-two-checkpoint.py
stage1=build/stage1/bootstrap
stage2=build/stage2
transport=$RUNNER_TEMP/stage2-transfer
saved_path=$RUNNER_TEMP/stage2-public-tree
unset SOURCE_BYTES BATCH BATCH_BYTES
test "$(git -C .. rev-parse HEAD)" = "$GITHUB_SHA"
git -C .. diff --no-ext-diff --exit-code "$upstream" -- antt rattle x86-model
grep -qw avx2 /proc/cpuinfo
free -h
df -h .
mkdir -p "$transport"
python3 "$tool" selftest

paths=(
  build/stage1/bootstrap
  build/compiler/backend/abi/tables/listings/src/lib.rt
  build/compiler/proving/logic-hashes/src/lib.rt
  build/compiler/cli/source-hash/src/lib.rt
)
verify_stage1() {
  test ! -L "$stage1"
  sha256sum --check <<'HASHES'
afa2ab2610a69e38f57c0628b600283de3cd6e138a14242dfe8e93715982b764  build/stage1/bootstrap
2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5  build/compiler/backend/abi/tables/listings/src/lib.rt
180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61  build/compiler/proving/logic-hashes/src/lib.rt
0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2  build/compiler/cli/source-hash/src/lib.rt
HASHES
}

if [[ $phase == preflight ]]; then
  archive=$RUNNER_TEMP/stage1-identical.zip
  printf '2d515b1738efc3382630777b9a469f7919689a78aced655612e4864dd3bc5413  %s\n' "$archive" | sha256sum --check
  python3 "$tool" unpack-previous "$archive" build
fi

if [[ $salvage ]]; then
  test -s "$saved_path" || exit 0
  IFS= read -r staged < "$saved_path"
else
  verify_stage1
  staged=$(mktemp -d /tmp/rattle-public-stage2.XXXXXXXX)
  chmod 0755 "$staged"
  printf '%s\n' "$staged" > "$saved_path"
  git -C .. archive --format=tar "$upstream" rattle | tar -x --no-same-owner -C "$staged"
  test ! -e "$staged/.git"
  test ! -e "$staged/rattle/.git"
  for p in "${paths[@]}"; do
    install -D -m 0644 "$p" "$staged/rattle/$p"
  done
  chmod 0555 "$staged/rattle/$stage1"
fi

[[ $staged =~ ^/tmp/rattle-public-stage2\.[A-Za-z0-9]{8}$ && -d $staged && ! -L $staged && -O $staged ]]
cd "$staged/rattle"
source bootstrap/steps.sh
verify_stage1
install -d -m 0777 "$stage2"

if [[ ! $salvage ]]; then
  # Shell keeps repository credentials, runner paths, tools and caches out
  # of the compiler mount. Test the actual tree, UID and network namespace.
  export RUN_UNDER="bash $project/../universal/tools/stage-two-cage.sh"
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
    FILE *out=fopen("/src/rattle/build/stage2/cage.ok","wx");
    if (!out) return 100;
    return fclose(out);
}
C
  cc -Werror -Wall -static -o build/stage1/cage-canary "$RUNNER_TEMP/checkout-canary.c"
  chmod 0555 build/stage1/cage-canary
  $RUN_UNDER build/stage1/cage-canary
  test -f "$stage2/cage.ok"
  rm "$stage2/cage.ok"
  echo 'Verified actual compiler cage: unprivileged, no non-loopback network, public source read-only, output writeable, no checkout metadata or runner home.'
fi

if [[ $phase == preflight ]]; then
  test -x "$stage1"
  echo 'Exact previous Stage 1 compiler and generated sources verified; no rebuild.'
  exit 0
fi

crate_list=$(crates compiler/cli/rattle)
mapfile -t all <<< "$crate_list"
(( ${#all[@]} >= 60 && ${#all[@]} < 150 ))
n=$(printf '%s\n' "${all[@]}" | sort -u | wc -l)
(( n == ${#all[@]} ))
mid=$(( (${#all[@]}+1)/2 ))
first=("${all[@]:0:mid}")
second=("${all[@]:mid}")
products() {
  local package base
  for package; do
    base=$(name "$package")
    printf '%s\n' "$base.interface" "$base.codegen-interface" "$base.object"
  done
}
mapfile -t early_files < <(products "${first[@]}")
mapfile -t full_files < <(products "${all[@]}")
full_files+=(antt.shims rattle.imports)
ledger=$transport/$phase-completed.txt

if [[ $salvage ]]; then
  [[ $phase == part-one || $phase == part-two ]]
  test -s "$ledger" || exit 0
  mapfile -t finished < "$ledger"
  if [[ $phase == part-one ]]; then
    expected=("${first[@]}")
    prior=()
  else
    expected=("${second[@]}")
    prior=("${early_files[@]}")
  fi
  (( ${#finished[@]} <= ${#expected[@]} ))
  for ((i=0;i<${#finished[@]};i++)); do
    test "${finished[i]}" = "${expected[i]}"
  done
  mapfile -t additional < <(products "${finished[@]}")
  python3 "$tool" pack "$stage2" "$transport/$phase-partial.zip" "$phase-partial" "${prior[@]}" "${additional[@]}"
  exit 0
fi

compile_slice() {
  local package obj
  for package; do
    printf '[%s] compiling %s\n' "$(date -u +%FT%TZ)" "$package"
    (
      source_step "$stage1" "$stage2" "$package" object &
      obj=$!
      trap 'kill "$obj" 2>/dev/null || true; wait "$obj" 2>/dev/null || true' EXIT
      source_step "$stage1" "$stage2" "$package" interface
      source_step "$stage1" "$stage2" "$package" codegen-interface
      wait "$obj"
      trap - EXIT
    )
    printf '%s\n' "$package" >> "$ledger"
    printf '[%s] finished %s\n' "$(date -u +%FT%TZ)" "$package"
  done
}

save_outputs() {
  local kind=$1
  shift
  local bundle=$transport/$kind.zip
  python3 "$tool" pack "$stage2" "$bundle" "$kind" "$@"
  printf 'digest=%s\n' "$(sha256sum "$bundle" | cut -d ' ' -f 1)" >> "$GITHUB_OUTPUT"
}

case "$phase" in
  part-one)
    compile_slice "${first[@]}"
    save_outputs part-one "${early_files[@]}"
    ;;
  part-two)
    python3 "$tool" restore "$stage2" "$transport/part-one.zip" part-one "$PRECEDING_DIGEST" "${early_files[@]}"
    compile_slice "${second[@]}"
    source_step "$stage1" "$stage2" compiler/antt shims
    step "$stage1" "$stage2" rattle imports "$stage2"/*.object
    save_outputs part-two "${full_files[@]}"
    ;;
  link)
    python3 "$tool" restore "$stage2" "$transport/part-two.zip" part-two "$PRECEDING_DIGEST" "${full_files[@]}"
    # Rust/AnTT is built in the original pinned checkout, outside the
    # compiler cage. Only the locally built pinned image is staged into it.
    (
      cd "$project"
      source bootstrap/steps.sh
      install -D -m 0644 "$staged/rattle/build/stage2/antt.shims" build/stage2/antt.shims
      install -D -m 0644 "$staged/rattle/build/stage2/rattle.imports" build/stage2/rattle.imports
      (cd ../antt && rustup target add x86_64-unknown-linux-musl && cargo fetch --locked --target x86_64-unknown-linux-musl)
      build_image
      install -D -m 0444 "$image" "$staged/rattle/$image"
    )
    # Only expose a copy of the pinned locally built Rust/AnTT image to the
    # linker. The previous compiler still writes only its Stage 2 directory.
    link "$stage1" "$stage2" rattle --image "$image"
    test ! -L "$stage2/rattle"
    readelf -h "$stage2/rattle" | tee "$RUNNER_TEMP/stage-two-elf-header"
    grep -E 'Machine: +Advanced Micro Devices X86-64' "$RUNNER_TEMP/stage-two-elf-header"
    if readelf -l "$stage2/rattle" | grep -F 'INTERP'; then exit 1; fi
    set +e
    (ulimit -f 2048; timeout 45s $RUN_UNDER "$stage2/rattle") \
       > "$RUNNER_TEMP/stage2-cmd.stdout" 2> "$RUNNER_TEMP/stage2-cmd.stderr"
    rc=$?
    set -e
    test "$rc" = 1
    test ! -s "$RUNNER_TEMP/stage2-cmd.stdout"
    grep -Fx 'usage: rattle STEP --crate-name NAME --output FILE [OPTION]... INPUT...' "$RUNNER_TEMP/stage2-cmd.stderr"

    install -m 0555 "$stage2/rattle" "$transport/rattle-stage2"
    install -m 0555 "$image" "$transport/antt-musl-image"
    (cd "$transport" && sha256sum rattle-stage2 antt-musl-image | tee stage2-sha256.txt)
    echo 'Stage 2 linked and CLI smoke passed. No Stage 3, fixed point or per-program proof claimed.'
    ;;
  *) exit 2 ;;
esac
