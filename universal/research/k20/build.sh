#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")/.." && pwd)
out=$1
mkdir -p "$out"
python3 "$base/k20/lift.py" "$base/k19/evidence" "$out"
test "$(sha256sum "$base/k14/evidence/generated-stdout.c" | cut -d' ' -f1)" = 4f3733cb610d184e20e28067745b3a86bbc1844cf0088758296dd94ac4b5a9bd
python3 - "$base" "$out" <<'PY'
from pathlib import Path
import sys
root,out = map(Path,sys.argv[1:])
for src,dst,name in [
    ('k13/seam.c','syscall.c','write_linux_stdout_boundary'),
    ('k14/evidence/generated-stdout.c','writer.c','write_directly_from_original_mir'),
]:
    a=(root/src).read_text()
    needle=f'__attribute__((export_name("{name}")))\n'
    assert a.count(needle)==1
    (out/dst).write_text(a.replace(needle,''))

PY
clang-18 --version > "$out/clang.txt"
wasm-ld-18 --version > "$out/linker.txt"
c() { clang-18 --target=wasm32 -O2 -matomics -mbulk-memory -Wall -Wextra -Werror -ffreestanding -fno-builtin -nostdlib "$@"; }
w() { wasm-ld-18 --entry=_start --export-memory --initial-memory=262144 --max-memory=262144 --stack-first -z stack-size=172032 --fatal-warnings "$@"; }
# Go via actual LLVM object files and the same linker, not delegates loaded by JS.
clang-18 --target=wasm32 -matomics -mbulk-memory -c "$out/verified-core.s" -o "$out/core.o"
c -c "$out/linked-main.c" -o "$out/main.o"
c -c "$out/writer.c" -o "$out/stdout.o"
c -c "$out/syscall.c" -o "$out/syscall.o"
c -c "$base/k20/link.c" -o "$out/start-original.o"
c -DSOURCE_MUTANT=1 -c "$base/k20/link.c" -o "$out/start-mutant.o"
for variant in original mutant; do
  w "$out/start-$variant.o" "$out/main.o" "$out/stdout.o" "$out/syscall.o" "$out/core.o" --Map="$out/$variant.map" -o "$out/$variant.wasm"
  grep -q 'k20_workspace' "$out/$variant.map"
  grep -q 'k20_drop_iter' "$out/$variant.map"
  grep -q 'core_scalar' "$out/$variant.map"
done
# Negative control: losing the original iterator/scalar object is a link failure,
# never an unresolved import supplied silently by the host.
if w "$out/start-original.o" "$out/main.o" "$out/stdout.o" "$out/syscall.o" -o "$out/invalid.wasm" 2>"$out/missing-core.log"; then
  echo "ERROR: link succeeded without authentic Core"; exit 1
fi
grep -q 'undefined symbol: k20_init' "$out/missing-core.log"
grep -q 'undefined symbol: core_scalar' "$out/missing-core.log"
