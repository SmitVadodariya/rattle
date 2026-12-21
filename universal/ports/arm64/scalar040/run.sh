#!/usr/bin/env bash
# On an existing free native Linux AArch64 runner. No sudo, qemu or cross-execution.
set -euo pipefail
export LC_ALL=C
[[ "$(uname -sm)" = 'Linux aarch64' ]]
here=$(cd "$(dirname "$0")" && pwd)
mirror=$(cd "$1" && pwd)
src=$(cd "$2" && pwd)
test "$(git -C "$mirror" rev-parse HEAD)" = a1faec4ceb7df007bfaee005779f40930c5bf01f
base="$src/universal/research"
cd "$mirror"
mkdir -p stage/k18 stage/k19
download(){ cp "$base/$1" "stage/$2"; }; fetch(){ download "$@"; }
download k9/evidence/source.json source.json
download k5/evidence/positive.antt k5.antt
download k8/evidence/positive.antt k8.antt
download k10/evidence/core.json core.json
download k7/evidence/resolved.json witness.json
download k10/evidence/original_edges.json edges.json
download k14/lower.py k14.py
download k14/original-pins.json pins.json
download k14/evidence/generated-stdout.c original-generated.c
for p in write-directly write-once io-write io-decode linux-write start-for slice-as-ptr slice-len slice-split-at; do
  download "k12/evidence/original-$p.txt" "original-$p.txt"
done
download k15/lower/lower.py k15.py
download k15/lower/original-pins.json decimal-pins.json
download k15/evidence/generated-decimal.c original-decimal.c
download k15/evidence/static-symbols.tsv symbols.tsv
for p in spell.txt put-four.txt put-two.txt pairs.raw; do download "k15/evidence/$p" "$p"; done
echo 'ea48b19630159f40e207ff5b6a457b11a5f81a4775d4652e44fc31f2dcd1d388  iterator/l2_scalar.s' | sha256sum -c -
python3 iterator/lifecycle.py stage
python3 stdout/lower_rv64.py stage
python3 stdout/decimal_rv64.py stage
python3 stdout/decimal_oracle.py stage
fetch k16/evidence/generated-formatter-batch.c formatter-canonical.c
fetch k17/evidence/generated-stream.c stream-canonical.c
fetch k18/evidence/generated-display.c display-canonical.c
fetch k16/lower/lower.py k16-lower.py
fetch k17/lower/lower.py k17-lower.py
fetch k18/lower/lower.py k18-lower.py
fetch k18/lower/original-pins.json k18-pins.json
fetch k18/evidence/literal-pool.json literal-pool.json
for n in fmt-to-u32 from-utf8 integer-show original040 printer-begin printer-display radix-digit-bits; do
  fetch "k18/evidence/$n.txt" "k18/$n.txt"
done
fetch k17/evidence/printer-print.txt k18/printer-print.txt
fetch k12/evidence/u32-Display-impl.txt k18/u32-Display-impl.txt
(cd k17-stream && sha256sum -c SHA256SUMS)
python3 k17-stream/lower_rv64.py stage/formatter-canonical.c stage/stream-canonical.c stage/generated-lp64-stream.c
python3 k18-display/lower_rv64.py stage | tee stage/source-proof.txt
fetch k19/lower/lower.py k19-lower.py
fetch k19/lower/original-pins.json k19-pins.json
fetch k19/evidence/generated-main.c main-canonical.c
fetch k19/evidence/original-main.rt original-main.rt
fetch k19/evidence/mutant-main.rt mutant-main.rt
for n in original-main mutant-main option-drop-impl option-drop original-scalar printer-drop-impl printer-drop wrapping-add wrapping-mul; do
  fetch "k19/evidence/$n.txt" "k19/$n.txt"
done
python3 k19-entry/lower_rv64.py stage | tee stage/entry-source-proof.txt
python3 "$here/arm64.py" stage/scalar.s stage/lifecycle.s iterator/l2_scalar.s
cat "$here/check-layout.h" >> stage/generated-lp64-entry.c
# Rename only the internal C entry; use original C semantics and all support checks.
cc=(gcc -O2 -mno-outline-atomics -ffreestanding -fno-builtin -fno-tree-loop-distribute-patterns -fno-stack-protector -fno-pic -fno-pie -ffunction-sections -fdata-sections -Wall -Wextra -Werror -fno-unwind-tables -fno-asynchronous-unwind-tables)
for input in original mutant; do
  mode=0; [[ "$input" = original ]] || mode=1
  bin="stage/$input.elf"
  "${cc[@]}" -DSELECT_SEED_MUTANT="$mode" -Drv64_040_entry=rattle040_entry -nostdlib -static -no-pie -Wl,--gc-sections,--build-id=none,-z,noexecstack,-e,_start \
   "$here/crt.S" k19-entry/memory.c stage/generated-lp64-entry.c stage/generated.c stage/rv64-decimal.c stage/scalar.aarch64.S stage/lifecycle.aarch64.S iterator/l2_scalar.aarch64.S -o "$bin"
  readelf -h -l -d "$bin" >"$bin.info"
  grep -Eq 'Machine:.*AArch64' "$bin.info"
  ! grep -Eq 'INTERP|NEEDED' "$bin.info" || exit 1
  test -z "$(nm -u "$bin")"
  objdump -d --disassemble=_start "$bin" > "$bin.start"
  objdump -d --disassemble=write_linux_stdout_boundary "$bin" > "$bin.write"
  grep -w svc "$bin.start"; grep -w svc "$bin.write"
done
mkdir -p stage/arm64
python3 "$here/verify.py" stage/arm64 "$PWD/stage/original.elf" "$PWD/stage/mutant.elf"
cmp stage/expected-040.txt stage/arm64/original.stdout
{ uname -smr; gcc -dumpmachine; gcc -dumpfullversion; git -C "$src" rev-parse HEAD; git rev-parse HEAD; } >stage/arm64/host.txt
