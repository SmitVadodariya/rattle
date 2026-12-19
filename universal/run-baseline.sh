#!/usr/bin/env bash
# Run from a *fresh, isolated* Linux checkout without credentials.
# By default only inspects the machine. Never provisions a runner, changes
# installed toolchains, or shares results/caches.
set -euo pipefail
mode=${1:---check}; case "$mode" in --check|--run) ;; *) echo "usage: bash universal/run-baseline.sh [--check|--run]" >&2; exit 64;; esac
root=$(git rev-parse --show-toplevel)
cd "$root"
bad=0
check() { if "$@"; then printf 'PASS %s\n' "$*"; else printf 'BLOCK %s\n' "$*"; bad=1; fi; }
read -r mem _ < <(awk '/^MemTotal:/ {print $2, $3}' /proc/meminfo)
# Honor tighter container limits rather than treating host memory as allocatable.
for f in /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory/memory.limit_in_bytes; do
  if [[ -r "$f" ]]; then
    read -r lim < "$f"
    if [[ "$lim" =~ ^[0-9]+$ ]] && (( lim / 1024 < mem )); then mem=$((lim/1024)); fi
  fi
done
if (( BASH_VERSINFO[0] < 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] < 4) )); then echo 'BLOCK Bash >= 4.4'; bad=1; fi
avail=$(df -Pk . | awk 'END {print $4}')
printf 'revision=%s cpus=%s effective_MemTotal_KiB=%s checkout_disk_available_KiB=%s\n' "$(git rev-parse HEAD)" "$(nproc)" "$mem" "$avail"
check test "$(uname -s)" = Linux
check test "$(uname -m)" = x86_64
check grep -qw avx2 /proc/cpuinfo
# For the independent both-kernel recheck upstream reports ~41 GB;
# it is deliberately a separate gate.
check test "$mem" -ge 33554432  # 32 GiB usable (conservative)
check test "$avail" -ge 97656250  # 100 GB (decimal) in KiB, rounded
for t in gcc bazel rustup cargo sha256sum cmp tee; do check command -v "$t"; done
check test -f antt/Cargo.lock
check test -f rattle/bootstrap.sh
if [[ -e rattle/build || -L rattle/build ]]; then echo 'Use a new checkout, not a pre-existing build directory.'; bad=1; fi
check test -z "$(git status --porcelain)"
if [[ $(git config --bool --get core.sparseCheckout || true) == true ]]; then echo 'BLOCK complete checkout required'; bad=1; fi
(( bad == 0 )) || { echo 'Not ready. No bootstrap or tests started.' >&2; exit 2; }
[[ "$mode" == --run ]] || { echo 'Preflight only; nothing built.'; exit 0; }
# --run is intended only on a disposable sandbox without shared Bazel/Cargo
# or AnTT caches. Give the sandbox at least the disk budget above.
out=$(mktemp -d "${TMPDIR:-/tmp}/rattle-evidence.XXXXXXXX")
printf 'Evidence: %s\n' "$out"
exec > >(tee "$out/transcript.log") 2>&1
mark() { printf '\n[%s] %s\n' "$(date -u +%FT%TZ)" "$*"; }
mark toolchain
git rev-parse HEAD
(cd antt && rustc -vV && cargo --version && rustup target list --installed | grep -Fx x86_64-unknown-linux-musl)
gcc --version; bazel --version
cd rattle
mark bootstrap
./bootstrap.sh
sha256sum build/rattle | tee "$out/rattle.sha256"
for dir in build/stage4 build/stage5; do test -d "$dir"; done
diff --recursive --brief build/stage4 build/stage5
mark cat-fixtures
# Exercise the documented user-facing target with exact byte comparisons.
for sample in empty text binary; do
  case "$sample" in
    empty) : > "$out/input";;
    text) printf 'Rattle baseline\n' > "$out/input";;
    binary) printf '\000\001\177\200\377\n' > "$out/input";;
  esac
  bazel run //tests/programs/cat < "$out/input" > "$out/output"
  cmp "$out/input" "$out/output"
done
mark stack-test; bazel test //tests/runner/stack:stack_test
mark first-suite; bazel test --define checked=off //...
mark compiler-verdicts; bazel test //compiler:proved //compiler:verdicts
mark 'baseline complete, not the independent two-kernel recheck'
