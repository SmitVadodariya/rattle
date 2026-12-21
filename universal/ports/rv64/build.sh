#!/usr/bin/env bash
# Usage: bash build.sh PRODUCER.zip NEW_OUTPUT [qemu-riscv64[-static]]
set -euo pipefail
export LC_ALL=C
[[ $# == 2 || $# == 3 ]] || { echo 'usage: bash build.sh PRODUCER.zip NEW_OUTPUT [QEMU]' >&2; exit 2; }
a=$(realpath "$1")
out=$(realpath -m "$2")
tool=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mkdir -- "$out"
mkdir -- "$out/stage"
cd "$out"
python3 "$tool/prepare.py" "$a" typed
python3 "$tool/admit.py" typed stage | tee stage/admission.log
cp typed/*.status typed/*.jsonl typed/*.mir typed/*.rt typed/*.rejection stage/
sha256sum typed/*-native-x64.elf > stage/reference-x64.sha256
cp "$tool/verify.py" "$tool/trusted-candidate.json" stage/
common=(-march=rv64gc -mabi=lp64d -O2 -ffreestanding -fno-builtin -fno-pic -fno-pie -fno-lto -fno-optimize-sibling-calls -ffunction-sections -fdata-sections -fno-unwind-tables -fno-asynchronous-unwind-tables -Wall -Wextra -Werror)
link(){
    riscv64-linux-gnu-gcc "${common[@]}" -nostdlib -nostartfiles -nodefaultlibs -no-pie -static \
      -Wl,--gc-sections,--build-id=none,-z,noexecstack,-e,_start "$tool/exit.S" "$@"
}
for f in stage/*.c; do
    riscv64-linux-gnu-gcc "${common[@]}" -c "$f" -o "${f%.c}.o"
done
leaf=$(cat stage/leaf.symbol)
[[ "$leaf" =~ ^rattle_fn_[1-9][0-9]{1,19}$ ]]
for variant in original mutant; do
    defines=()
    if [[ "$variant" == mutant ]]; then defines+=(-DMUT=1); fi
    link stage/"$variant"-*.o -o "stage/$variant.elf"
    link "-Wl,--wrap=$leaf" "-DLEAF=$leaf" "${defines[@]}" "$tool/observe-abi.S" stage/"$variant"-*.o -o "stage/observe-$variant.elf"
done
link "-Wl,--wrap=$leaf" "-DLEAF=$leaf" "$tool/observe-abi.S" stage/mutant-*.o -o stage/wrong-stack.elf
for b in stage/*.elf; do
    test -z "$(riscv64-linux-gnu-nm --undefined-only "$b")"
    readelf -h -l -A "$b" >"$b.info"
    grep -Eq 'Machine:.*RISC-V' "$b.info"
    grep -Eq 'Flags:.*double-float ABI' "$b.info"
    grep -Eq 'Tag_RISCV_stack_align: 16-bytes' "$b.info"
    python3 -c 'import sys; assert int(sys.argv[1],16)==int(sys.argv[2],16)' \
      "$(readelf -h "$b" | awk '/Entry point address:/{print $4}')" \
      "$(riscv64-linux-gnu-nm "$b" | awk '$3=="_start"{print $1}')"
done
for variant in original mutant; do
    for o in stage/"$variant"-*.o; do
        riscv64-linux-gnu-objdump --reloc "$o" >"$o.relocations"
    done
    grep -Eh "R_RISCV_CALL(_PLT)?[[:space:]]+$leaf$" stage/"$variant"-*.relocations
    riscv64-linux-gnu-objdump -d "stage/$variant.elf" >"stage/$variant.disasm"
    grep -Eq "jal.*<$leaf>" "stage/$variant.disasm"
    riscv64-linux-gnu-objdump -d "stage/observe-$variant.elf" >"stage/observe-$variant.disasm"
    grep -Eq "jal.*<__wrap_$leaf>" "stage/observe-$variant.disasm"
    grep -Eq "[[:space:]]j[[:space:]].*<$leaf>" "stage/observe-$variant.disasm"
    grep -Eq '[[:space:]]ld[[:space:]]+t1,0\(sp\)' "stage/observe-$variant.disasm"
done
ulimit -c 0
if [[ $# == 3 ]]; then
    [[ "$(basename -- "$3")" =~ ^qemu-riscv64(-static)?$ ]] || { echo 'unknown QEMU runner' >&2; exit 2; }
    python3 stage/verify.py stage stage/qemu.json "$(command -v -- "$3")"
else
    [[ "$(uname -sm)" == 'Linux riscv64' ]] || { echo 'native replay requires Linux riscv64' >&2; exit 2; }
    python3 stage/verify.py stage stage/native.json
fi
cd stage
for source in "$tool"/*.py "$tool"/*.S "$tool"/*.sh "$tool"/*.sha256 "$tool"/*.json; do
  read -r h _ < <(sha256sum "$source")
  printf '%s  %s\n' "$h" "$(basename "$source")"
done | sort > port-inputs.sha256
# Build the manifest only after selecting the file that actually exists.
checks=(*.elf *.elf.info *.status *.c *.jsonl *.mir *.rt *.rejection *.relocations *.disasm admission.json verify.py leaf.symbol trusted-candidate.json reference-x64.sha256 port-inputs.sha256)
if [[ -f qemu.json ]]; then checks+=(qemu.json qemu.json.diag); else checks+=(native.json native.json.diag); fi
sha256sum "${checks[@]}" > input.sha256
