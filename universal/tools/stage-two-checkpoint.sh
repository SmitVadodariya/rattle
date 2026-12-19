#!/usr/bin/env bash
# Scheduling and verification wrapper around the pinned upstream Stage 2 steps.
set -euo pipefail
phase=$1
salvage=
if [[ $phase == salvage ]]; then salvage=1; phase=$2; fi
cd rattle
upstream=3237c1496bb7566637d2bacf51c67d8c984d4e56
producer=ca9897e41fdbb441f3f96b2045efa68bfe270852
tool=../universal/tools/stage-two-checkpoint.py
stage1=build/stage1/bootstrap
stage2=build/stage2
transport=$RUNNER_TEMP/stage2-transfer
unset SOURCE_BYTES BATCH BATCH_BYTES
source bootstrap/steps.sh
test "$(git -C .. rev-parse HEAD)" = "$GITHUB_SHA"
git -C .. diff --no-ext-diff --exit-code "$upstream" -- antt rattle x86-model
grep -qw avx2 /proc/cpuinfo
free -h
df -h .
mkdir -p "$transport" build/stage1
python3 "$tool" selftest

verify_stage1() {
  test ! -L "$stage1"
  sha256sum --check <<'HASHES'
afa2ab2610a69e38f57c0628b600283de3cd6e138a14242dfe8e93715982b764  build/stage1/bootstrap
2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5  build/compiler/backend/abi/tables/listings/src/lib.rt
180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61  build/compiler/proving/logic-hashes/src/lib.rt
0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2  build/compiler/cli/source-hash/src/lib.rt
HASHES
  chmod 0555 "$stage1"
}

if [[ $phase == recover ]]; then
  outer=$RUNNER_TEMP/stage1-github-artifact.zip
  printf '%s  %s\n' ae85961d566d64e484c86746311f68e20da5236dcf1a79e1870556db05b9d207 "$outer" | sha256sum --check
  inner=$RUNNER_TEMP/stage-one-checkpoint.zip
  python3 "$tool" unpack-old "$outer" "$inner"
  export ANTT_CACHE_DIR=$RUNNER_TEMP/private-stage-two-stage-one-rebuild
  export RATTLE_PHASE=backend JOBS=2 JOB_MEMORY=4
  helper=../universal/tools/stage-one-checkpoint.py
  python3 "$helper" generate
  (cd ../antt && rustup target add x86_64-unknown-linux-musl)
  build_antt
  generate_sources
  bootstrap/mounts/generate.sh
  identity=$RUNNER_TEMP/stage-one-build-identity
  {
    printf 'Upstream: %s\n' "$upstream"
    (cd ../antt && rustc -vV)
    sha256sum build/cargo/release/antt \
      build/compiler/backend/abi/tables/listings/src/lib.rt \
      build/compiler/proving/logic-hashes/src/lib.rt \
      build/compiler/cli/source-hash/src/lib.rt \
      bootstrap/checkpoint-generated.sh reference/stage0/checkpoint-generated.sh
  } > "$identity"
  # The outer archive has the immutable platform digest above. Inside, retain
  # the original Stage 1 provenance guard for exactly this known producer.
  env GITHUB_RUN_ID=50493443067 GITHUB_RUN_ATTEMPT=1 GITHUB_SHA="$producer" \
    python3 "$helper" restore "$stage1.work" "$inner" "$identity" 1 "$(sha256sum "$inner" | cut -d ' ' -f 1)"
  (source bootstrap/checkpoint-generated.sh; compile_with_antt "$stage1")
  verify_stage1
  echo 'Stage 1 binary exactly matches the successful earlier build; original frontend was not repeated.'
  exit 0
fi

verify_stage1
install -d -m 0777 "$stage2"
if [[ ! $salvage ]]; then
# Prove not just that bwrap starts, but that the real checkout is read-only
# and the intended output mount is writeable at the selected UID.
export RUN_UNDER='bash ../universal/tools/stage-two-cage.sh'
cat > "$RUNNER_TEMP/checkout-canary.c" <<'C'
#include <stdio.h>
#include <unistd.h>
int main(void) {
    if (getuid()!=65534 || getgid()!=65534 || access("/src/rattle/bootstrap.sh",R_OK) ||
        !access("/src/rattle/bootstrap.sh",W_OK) || !access("/src/.git/config",F_OK)) return 97;
    FILE *out = fopen("/src/rattle/build/stage2/cage.ok","wx");
    if (!out) return 98;
    return fclose(out);
}
C
cc -static -o build/stage1/cage-canary "$RUNNER_TEMP/checkout-canary.c"
chmod 0555 build/stage1/cage-canary
$RUN_UNDER build/stage1/cage-canary
test -f "$stage2/cage.ok"
rm "$stage2/cage.ok"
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
    (cd ../antt && rustup target add x86_64-unknown-linux-musl && cargo fetch --locked --target x86_64-unknown-linux-musl)
    build_image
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
