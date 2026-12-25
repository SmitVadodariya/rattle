#!/usr/bin/env bash
# Pinned independent listing/MIR preparation, not a correctness proof.
set -euo pipefail
shopt -s inherit_errexit

readonly BASE=3237c1496bb7566637d2bacf51c67d8c984d4e56
readonly SELF="$(realpath "$0")"
readonly SOURCE="$(realpath "${SOURCE:-${GITHUB_WORKSPACE:?}/source}")"
readonly RECEIPT="${RECEIPT:-${RUNNER_TEMP:?}/verified-listing-receipt}"
export SOURCE RECEIPT
export LC_ALL=C

if [[ "${1:-}" == cage-exec ]]; then
  shift
  [[ "$(realpath "$1")" == "$SOURCE/rattle/build/listing" && -f "$1" && ! -L "$1" ]]
  shift
  # listing is a reference-produced x86-64 static executable. It needs stdin,
  # arguments and stdout, not ambient runner files or network access.
  exec sudo -n bwrap --unshare-all --unshare-user --uid 65534 --gid 65534 --cap-drop ALL \
    --die-with-parent --clearenv --setenv LC_ALL C --setenv HOME /tmp \
    --ro-bind "$SOURCE/rattle/build/listing" /listing \
    --tmpfs /tmp --dev /dev --chdir / /listing "$@"
fi

mkdir -p "$RECEIPT"
cd "$SOURCE"
[[ "$(git rev-parse HEAD)" == "$BASE" ]]
git diff --exit-code -- antt rattle x86-model
cd rattle

run_bounded() {
  local label=$1 duration=$2
  shift 2
  local status=0
  set +e
  /usr/bin/time -v -o "$RECEIPT/$label.time" \
    timeout --kill-after=30s "$duration" "$@" 2>&1 | tee "$RECEIPT/$label.log"
  local -a results=("${PIPESTATUS[@]}")
  set -e
  status="${results[0]}"
  if ((results[1] != 0)); then status="${results[1]}"; fi
  printf '%s\t%s\n' "$label" "$status" >> "$RECEIPT/exit-status.tsv"
  tail -c 5000 "$RECEIPT/$label.log" || :
  return "$status"
}

case "${1:-}" in
  prepare)
    printf '%s\n' "$BASE" > "$RECEIPT/source.commit"
    uname -a > "$RECEIPT/host.txt"
    free -h >> "$RECEIPT/host.txt"
    df -h . >> "$RECEIPT/host.txt"
    grep -qw avx2 /proc/cpuinfo
    (cd ../antt; rustc -vV; cargo -V; rustup target add x86_64-unknown-linux-musl) >"$RECEIPT/toolchain.txt" 2>&1
    export CARGO_BUILD_JOBS=2
    run_bounded stage0 45m bash -euo pipefail -c '
      source bootstrap/steps.sh
      export ANTT_CACHE_DIR=$PWD/build/listing-generator.cache
      build_antt -j 2
      generate_sources
      bootstrap/mounts/generate.sh
    '
    for path in build/cargo/release/antt \
      build/compiler/backend/abi/tables/listings/src/lib.rt \
      build/compiler/proving/logic-hashes/src/lib.rt \
      build/compiler/cli/source-hash/src/lib.rt; do
      [[ -s "$path" && -f "$path" && ! -L "$path" ]]
    done
    sha256sum build/cargo/release/antt \
      build/compiler/backend/abi/tables/listings/src/lib.rt \
      build/compiler/proving/logic-hashes/src/lib.rt \
      build/compiler/cli/source-hash/src/lib.rt > "$RECEIPT/stage0-inputs.sha256"
    ;;
  listing)
    sha256sum --check --status "$RECEIPT/stage0-inputs.sha256"
    # Upstream stage0 uses <=4 GiB per parallel worker and retries failed
    # batches with fewer workers. A single oversized step may still fail
    # on this public runner: record that honestly rather than relax limits.
    export JOBS=2 JOB_MEMORY=4
    # listing.sh deliberately starts clean. No cached candidate program is
    # substituted for its reference-built listing.
    run_bounded listing 280m bootstrap/recheck/listing.sh build/listing
    [[ -f build/listing && -s build/listing && -x build/listing && ! -L build/listing ]]
    readelf -h build/listing > "$RECEIPT/listing-elf.txt"
    grep -Eq 'Machine:.*Advanced Micro Devices X86-64' "$RECEIPT/listing-elf.txt"
    readelf -lW build/listing > "$RECEIPT/listing-segments.txt"
    if grep -q 'INTERP' "$RECEIPT/listing-segments.txt"; then exit 1; fi
    sha256sum build/listing build/listing.crates > "$RECEIPT/listing.sha256"
    ;;
  mir)
    sha256sum --check --status "$RECEIPT/listing.sha256"
    export THREADS=1 RUN_UNDER="$SELF cage-exec"
    # Separate stdout (binary data) from diagnostics; only rename the
    # provisional output if the real command succeeds.
    status=0
    /usr/bin/time -v -o "$RECEIPT/mir.time" timeout --kill-after=30s 15m \
      bootstrap/recheck/mir.sh build/listing compiler/cli/verified \
      >build/verified.mir.partial 2>"$RECEIPT/mir.log" || status=$?
    printf 'mir\t%s\n' "$status" >> "$RECEIPT/exit-status.tsv"
    ((status == 0))
    python3 - <<'PY' | tee "$RECEIPT/mir-header.txt"
from pathlib import Path
import re, struct
p = Path("build/verified.mir.partial")
src = Path("compiler/limits/src/lib.rt").read_text()
m = re.search(r"^pub const DEFAULT_TYPE_DEPTH: u32 = ([0-9]+);$", src, re.M)
if not m:
    raise SystemExit("missing pinned default depth")
with p.open("rb") as f:
    head = f.read(12)
if len(head) != 12 or p.stat().st_size <= 12:
    raise SystemExit("truncated MIR")
depth, main = struct.unpack("<IQ", head)
if depth != int(m.group(1)):
    raise SystemExit("MIR depth differs from pinned default")
print(f"bytes={p.stat().st_size} default_depth={depth} main_id={main}")
PY
    mv build/verified.mir.partial build/verified.mir
    sha256sum build/verified.mir > "$RECEIPT/mir.sha256"
    printf 'reference_listing\tBUILT\nverified_mir\tPRODUCED_UNVERIFIED\nverdict_cache_chain\tNOT_BUILT\ncompiler_satisfies_claim\tNOT_TESTED\n' > "$RECEIPT/result.tsv"
    ;;
  checkpoint)
    printf 'source=%s\n%s\n' "$BASE" "$(date -u +%FT%TZ)" > "$RECEIPT/checkpoint.txt"
    if [[ -d build/listing.work && ! -L build/listing.work ]]; then
      find build/listing.work/src -maxdepth 1 -type f -name 'Crate_*.antt' -printf '.' 2>/dev/null \
        | wc -c | sed 's/^/named_crates=/' >> "$RECEIPT/checkpoint.txt" || :
      find build/listing.work/src -maxdepth 1 -type f -name 'Mir*.antt' -printf '.' 2>/dev/null \
        | wc -c | sed 's/^/mir_modules=/' >> "$RECEIPT/checkpoint.txt" || :
      # A failed listing-only run may leave useful reference-stage intermediates.
      # Keep them as quarantined evidence, not a verified listing or proof.
      # Limit the archive to avoid a runaway artifact on an ordinary free runner.
      if [[ ! -s "$RECEIPT/listing.sha256" ]] && [[ -z "$(find build/listing.work ! -type f ! -type d -print -quit)" ]] &&
         [[ "$(du -sb build/listing.work | cut -f1)" -le 838860800 ]]; then
        if timeout --kill-after=15s 5m tar -czf "$RECEIPT/UNVALIDATED-listing-work.tar.gz" -C build listing.work listing.crates &&
           [[ "$(stat -c %s "$RECEIPT/UNVALIDATED-listing-work.tar.gz")" -le 134217728 ]]; then
          (cd "$RECEIPT"; sha256sum UNVALIDATED-listing-work.tar.gz > UNVALIDATED-listing-work.sha256)
          printf 'partial_work_archive=retained_unvalidated\n' >> "$RECEIPT/checkpoint.txt"
        else
          rm -f "$RECEIPT/UNVALIDATED-listing-work.tar.gz"
          printf 'partial_work_archive=omitted_size_or_time_bound\n' >> "$RECEIPT/checkpoint.txt"
        fi
      else
        printf 'partial_work_archive=omitted_size_or_special_entry\n' >> "$RECEIPT/checkpoint.txt"
      fi
    fi
    if [[ -s "$RECEIPT/stage0-inputs.sha256" ]]; then
      sha256sum --check --status "$RECEIPT/stage0-inputs.sha256"
      mkdir -p "$RECEIPT/stage0"
      cp --parents build/cargo/release/antt \
        build/compiler/backend/abi/tables/listings/src/lib.rt \
        build/compiler/proving/logic-hashes/src/lib.rt \
        build/compiler/cli/source-hash/src/lib.rt "$RECEIPT/stage0"
    fi
    # Completed data are exact inputs/outputs, never unvalidated .partial
    # files. A future recheck must still validate these bytes against verdicts.
    for kind in listing mir; do
      if [[ -s "$RECEIPT/$kind.sha256" ]]; then
        sha256sum --check --status "$RECEIPT/$kind.sha256"
        if [[ "$kind" == listing ]]; then cp build/listing build/listing.crates "$RECEIPT/"; else cp build/verified.mir "$RECEIPT/"; fi
      fi
    done
    test -e "$RECEIPT/result.tsv" || printf 'compiler_satisfies_claim\tNOT_TESTED\n' > "$RECEIPT/result.tsv"
    ;;
  *) exit 2 ;;
esac
