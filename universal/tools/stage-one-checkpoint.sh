#!/usr/bin/env bash
# Only the orchestration is split; stage0.sh and steps.sh stay unmodified.
set -euo pipefail
phase=$1
cd rattle
upstream=3237c1496bb7566637d2bacf51c67d8c984d4e56
tool=../universal/tools/stage-one-checkpoint.py
work=build/stage1/bootstrap.work
artifact=$RUNNER_TEMP/stage-one-checkpoint.zip
identity=$RUNNER_TEMP/stage-one-build-identity
export RATTLE_PHASE=$phase
export ANTT_CACHE_DIR=$RUNNER_TEMP/private-stage-one-$phase
export JOBS=2 JOB_MEMORY=4
# Stick to the exact upstream compiler config and default batching.
unset SOURCE_BYTES BATCH BATCH_BYTES
source bootstrap/steps.sh

git -C .. cat-file -e "$upstream^{commit}"
test "$(git -C .. rev-parse HEAD)" = "$GITHUB_SHA"
git -C .. diff --no-ext-diff --exit-code "$upstream" -- antt rattle x86-model
grep -qw avx2 /proc/cpuinfo
test "$(nproc)" -ge 2
free -h
df -h .
python3 "$tool" selftest
python3 "$tool" generate
(cd ../antt && rustup target add x86_64-unknown-linux-musl)
build_antt
generate_sources
bootstrap/mounts/generate.sh
{
  printf 'Upstream: %s\n' "$upstream"
  (cd ../antt && rustc -vV)
  sha256sum build/cargo/release/antt \
    build/compiler/backend/abi/tables/listings/src/lib.rt \
    build/compiler/proving/logic-hashes/src/lib.rt \
    build/compiler/cli/source-hash/src/lib.rt \
    bootstrap/checkpoint-generated.sh reference/stage0/checkpoint-generated.sh
} > "$identity"
cat "$identity"

mkdir -p build/stage1
case "$phase" in
  frontend) test ! -e "$work" ;;
  backend)
    python3 "$tool" restore "$work" "$artifact" "$identity" \
      "$CHECKPOINT_ORIGIN" "$CHECKPOINT_DIGEST"
    ;;
  *) exit 2 ;;
esac

heartbeat() {
  local pause=
  trap 'if [[ -n "$pause" ]]; then kill "$pause" 2>/dev/null || true; fi; exit 0' TERM
  while :; do
    printf '[%s] stage 1 %s\n' "$(date -u +%FT%TZ)" "$phase"
    awk '/^MemAvailable:|^SwapFree:/ {print}' /proc/meminfo
    if test -d "$work/src"; then
      printf 'Named modules: '; find "$work/src" -maxdepth 1 -name 'Crate_*.antt' -type f -printf . | wc -c
      printf 'MIR modules: '; find "$work/src" -maxdepth 1 -name 'Mir[0-9]*.antt' -type f -printf . | wc -c
    fi
    sleep 180 & pause=$!
    wait "$pause" || break
  done
}
heartbeat & pulse=$!
trap 'kill "$pulse" 2>/dev/null || true; wait "$pulse" 2>/dev/null || true' EXIT
set +e
timeout --kill-after=30s 310m bash -euo pipefail -c '
  source bootstrap/checkpoint-generated.sh
  compile_with_antt build/stage1/bootstrap
'
rc=$?
set -e
printf 'Stage 1 %s command exit: %s\n' "$phase" "$rc"
if test -s "$work/proof.log"; then tail -n 5 "$work/proof.log"; fi
test "$rc" = 0 || exit "$rc"

case "$phase" in
  frontend)
    test ! -e build/stage1/bootstrap
    python3 "$tool" pack "$work" "$artifact" "$identity"
    printf 'digest=%s\norigin=%s\n' "$(sha256sum "$artifact" | cut -d ' ' -f 1)" "$GITHUB_RUN_ATTEMPT" >> "$GITHUB_OUTPUT"
    ;;
  backend)
    bin=build/stage1/bootstrap
    test -x "$bin" && test -s "$bin" && test ! -L "$bin"
    readelf -h "$bin" | tee "$RUNNER_TEMP/stage-one-elf-header"
    grep -E 'Machine: +Advanced Micro Devices X86-64' "$RUNNER_TEMP/stage-one-elf-header"
    if readelf -l "$bin" | grep -F 'INTERP'; then exit 1; fi
    sha256sum "$bin"
    # Do not feed any untrusted source to the unsandboxed compiler. This
    # first execution has no workspace, stdin, credentials or network.
    cage=$(mktemp -d /tmp/rattle-stage1.XXXXXXXX)
    chmod 0755 "$cage"
    install -m 0555 "$bin" "$cage/bootstrap"
    set +e
    (ulimit -f 2048; timeout 45s sudo -n bwrap --unshare-all --unshare-user --uid 65534 --gid 65534 --cap-drop ALL \
      --die-with-parent --clearenv --ro-bind "$cage/bootstrap" /exec --chdir / /exec) \
      < /dev/null > "$cage/stdout" 2> "$cage/stderr"
    smoke=$?
    set -e
    printf 'Isolated no-argument exit: %s\n' "$smoke"
    test "$smoke" = 1
    test ! -s "$cage/stdout"
    grep -Fx 'usage: rattle STEP --crate-name NAME --output FILE [OPTION]... INPUT...' "$cage/stderr"
    echo 'Stage 1 compiler produced and its CLI smoke passed; no Stage 2, fixed point, or program verdict was checked.'
    ;;
esac
