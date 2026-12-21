#!/usr/bin/env bash
# Build upstream AnTT natively and run two real Rattle Stage 0 host tasks.
set -euo pipefail
export LC_ALL=C
arch=$1
[[ "$(uname -s)" == Linux && "$(uname -m)" == "$arch" ]]
[[ "$arch" == aarch64 || "$arch" == x86_64 ]]
root=$(git rev-parse --show-toplevel)
out=$root/stage0-host-evidence
mkdir -p "$out"
export CARGO_TARGET_DIR="$RUNNER_TEMP/rattle-arm-stage0-target"
export ANTT_CACHE_DIR="$RUNNER_TEMP/rattle-arm-stage0-cache"
# AnTT defaults to fat LTO; the upstream bootstrap also allows the fast host profile.
export CARGO_PROFILE_RELEASE_LTO=false
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
# Do not change the version-locked source or disable release overflow checks.
(
  cd "$root/antt"
  { uname -smr; rustc --version --verbose; cargo --version; git rev-parse HEAD; grep '^MemTotal:' /proc/meminfo; } > "$out/host.txt"
  grep -Fx "host: $arch-unknown-linux-gnu" "$out/host.txt"
  /usr/bin/time -v cargo build --locked --release --package antt --jobs 2 >"$out/build.log" 2>&1 || {
    tail -100 "$out/build.log" >&2
    exit 1
  }
)
antt=$CARGO_TARGET_DIR/release/antt
readelf -h "$antt" | sed 's/^ *//' > "$out/elf.txt"
case "$arch" in
  aarch64) grep -Eq '^Machine:.*AArch64' "$out/elf.txt";;
  x86_64) grep -Eq '^Machine:.*X86-64' "$out/elf.txt";;
esac
sha256sum "$antt" | sed "s|$antt|antt|" > "$out/cli.sha256"
cd "$root/rattle"
# This is the same generator invocation as bootstrap::generate_sources, not prebuilt data.
(
  cat compiler/backend/abi/tables/listings/line.rt
  /usr/bin/time -v "$antt" nf --whole --no-cache --memory-limit 6GiB \
    compiler/backend/abi/tables/assembly/src/Print.antt text | tr -d '"'
) > "$out/listing.rt" 2> "$out/listing.log" || { cat "$out/listing.log" >&2; exit 1; }
test "$(wc -c <"$out/listing.rt")" -gt 1024
grep -q 'pub const GROUP_3:' "$out/listing.rt"
grep -q 'pub const BUILT_IN_BYTES:' "$out/listing.rt"
# Mounts are checked, not regenerated or silently patched.
bash reference/mounts/generate.sh --check > "$out/mounts.log" 2>&1 || { cat "$out/mounts.log" >&2; exit 1; }
probe=reference/src/ArmStage0Receipt.antt
test ! -e "$probe"
python3 "$root/universal/ports/arm64/stage0/prepare.py" "$probe" "$out/source.sha256"
printf '\npub mod ArmStage0Receipt\n' >> reference/src/Lib.antt
/usr/bin/time -v "$antt" nf --whole --no-cache --memory-limit 6GiB "$probe" verdict \
  > "$out/frontend.txt" 2> "$out/frontend.log" || { cat "$out/frontend.log" >&2; exit 1; }
printf '%s\n' '"accept,accept,accept,reject,reject"' | cmp - "$out/frontend.txt"
sha256sum "$out/listing.rt" "$out/frontend.txt"
wc -c "$out/listing.rt" "$out/frontend.txt"
