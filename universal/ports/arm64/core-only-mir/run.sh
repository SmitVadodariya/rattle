#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
arch=$1
case "$arch" in aarch64|x86_64) ;; *) exit 2;; esac
[[ "$(uname -sm)" = "Linux $arch" ]]
root=$(git rev-parse --show-toplevel)
here="$root/universal/ports/arm64/core-only-mir"
out="$root/core-mir-evidence"
mkdir -p "$out/portable"/{mir,parse,cases}
: "${RUNNER_TEMP:=$(mktemp -d)}"
export WORK="$RUNNER_TEMP/core-mir-work"
mkdir "$WORK"
export CARGO_TARGET_DIR="$RUNNER_TEMP/core-mir-cargo"
export ANTT_CACHE_DIR="$RUNNER_TEMP/core-mir-antt-cache"
export CARGO_PROFILE_RELEASE_LTO=false CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
export JOBS=2 JOB_MEMORY=4
# Save completed frontend products even on a controlled failure; no overlay,
# credentials, compiler executables or private files are in the work directory.
checkpoint() {
    local s=$?
    trap - EXIT
    printf '%s\n' "$s" >"$out/exit.status"
    if [ -f "$WORK/Crate_core" ]; then
        tar -C "$WORK" -czf "$root/core-mir-work.tgz" .
        sha256sum "$root/core-mir-work.tgz" >"$out/work.sha256"
    fi
    exit "$s"
}
trap checkpoint EXIT
cd "$root/rattle"
manifest="$RUNNER_TEMP/core-mir-crates"
{
    printf 'core %s/library/core/src/lib.rt\n' "$PWD"
    for c in branch import_case unresolved wrong_type; do
        printf '%s %s/cases/%s/main.rt core\n' "$c" "$here" "$c"
        cp "$here/cases/$c/main.rt" "$out/portable/cases/$c.rt"
    done
} >"$manifest"
(
    git ls-files -z -- library/core 'reference/**' bootstrap/modules.sh | xargs -0 sha256sum
    cd "$here"
    sha256sum cases/*/main.rt driver-tail.sh splice.py verify.py expected.tsv
) >"$out/portable/input.sha256"
driver=reference/stage0/.arm-core-frontend-only.sh
test ! -e "$driver"
python3 "$here/splice.py" reference/stage0/stage0.sh "$here/driver-tail.sh" "$driver"
bash -n "$driver"
cp "$here/expected.tsv" "$out/portable/expected.tsv"
(
    cd "$root/antt"
    { uname -smr; rustc --version --verbose; git rev-parse HEAD; grep '^MemTotal:' /proc/meminfo; } > "$out/host.txt"
    grep -Fx "host: $arch-unknown-linux-gnu" "$out/host.txt"
    /usr/bin/time -v cargo build --locked --release --package antt --jobs 2 >"$out/build.log" 2>&1 || {
        tail -80 "$out/build.log" >&2
        exit 1
    }
)
export ANTT="$CARGO_TARGET_DIR/release/antt"
readelf -h "$ANTT" >"$out/elf.txt"
sha256sum "$ANTT" | cut -d " " -f1 >"$out/host-cli.sha256"
case "$arch" in
    aarch64) grep -Eq 'Machine:.*AArch64' "$out/elf.txt";;
    x86_64) grep -Eq 'Machine:.*X86-64' "$out/elf.txt";;
esac
export MIR_EVIDENCE="$out/portable"
# Verify nothing is linked or executed: upstream driver is truncated before
# MIR batching, and the custom tail only asks AnTT for frontend terms.
printf '%q ' timeout --kill-after=15s 60m bash "$driver" --unproved "$manifest" "$RUNNER_TEMP/no-image" >"$out/command.txt"
printf '\n' >>"$out/command.txt"
status=0
/usr/bin/time -v -o "$out/frontend.time" timeout --kill-after=15s 60m bash "$driver" --unproved "$manifest" "$RUNNER_TEMP/no-image" >"$out/frontend.stdout" 2>"$out/frontend.stderr" || status=$?
printf '%s\n' "$status" >"$out/frontend.status"
if [ "$status" -ne 0 ]; then
    tail -100 "$out/frontend.stderr" >&2
    exit "$status"
fi
[[ ! -e "$RUNNER_TEMP/no-image" && ! -e "$WORK/proof.log" && ! -e "$WORK/made" ]]
python3 "$here/verify.py" "$out/portable" | tee "$out/portable/report.txt"
