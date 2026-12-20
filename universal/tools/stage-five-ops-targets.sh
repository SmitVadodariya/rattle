#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 1 && $1 =~ ^(wasm|arm64|riscv64)$ ]]
target=$1
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-ops-target-$target
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "N2 %s phase=%s status=%d\n" "$target" "$phase" "$rc"' EXIT
if [[ $target == wasm ]]; then
  [[ $(uname -sm) == 'Linux x86_64' ]]
  kind='WASM in Node on Linux x64'
  cc=node
elif [[ $target == arm64 ]]; then
  [[ $(uname -sm) == 'Linux aarch64' ]]
  cc=gcc objdump=objdump arch=AArch64 kind='native Linux ARM64'
  flags=()
else
  [[ $(uname -sm) == 'Linux x86_64' ]]
  cc=riscv64-linux-gnu-gcc objdump=riscv64-linux-gnu-objdump arch=RISC-V kind='QEMU user-mode on Linux x86-64'
  flags=(-march=rv64gc -mabi=lp64d)
  qemu=$(realpath "$(command -v qemu-riscv64-static)")
  readelf -l "$qemu" >"$receipt/emulator-elf.txt"
  ! grep -w INTERP "$receipt/emulator-elf.txt"
fi
{
  printf 'target=%s\nexecution=%s\nsource_n2_artifact=17357985120\n' "$target" "$kind"
  uname -sm
  "$cc" --version | sed -n '1p'
  if [[ $target == riscv64 ]]; then "$qemu" --version | sed -n '1p'; fi
} | tee "$receipt/platform.txt"
python3 - "$RUNNER_TEMP/n2-verified.zip" "$receipt" <<'PY'
import hashlib,re,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
with p.open("rb") as src:
    assert p.stat().st_size==1078648 and hashlib.file_digest(src,"sha256").hexdigest()=="7a53597e7e3e37a01e77aa148d85e665efb194285d8b70a0260b275e846d9e93"
with zipfile.ZipFile(p) as z:
    names=z.namelist()
    assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    ops=("add","sub","mul","and","copy","constant","mixed")
    for name in ["core.mir","fixture.mir","fixture.rt","native-x64.csv","independent.csv","products.sha256",*[f"{n}.tsv" for n in ops],*[f"{n}.provenance" for n in ops]]:
        info=z.getinfo(name)
        assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<=64*1024*1024
        with (o/name).open("xb") as out:out.write(z.read(name))
    seal = {}
    for row in (o/"products.sha256").read_text().splitlines():
        digest,path=row.split("  ",1);name=Path(path).name
        if name=="wasmreader":continue
        assert re.fullmatch(r"[0-9a-f]{64}",digest)
        assert name not in seal
        seal[name]=digest
    assert set(seal)=={"core.mir","fixture.mir","fixture.rt","native-x64.csv","independent.csv",*[f"{n}.tsv" for n in ops]}
    for n,d in seal.items():
        with (o/n).open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==d
    assert seal["native-x64.csv"]==seal["independent.csv"]=="8b2f311de7c7954ccafbaa4b2203b6f37d4515d4d56b2cbed90d4175dc7ab732"
PY
python3 "$repo/universal/tools/stage-five-ops-oracle.py" >"$receipt/expected.csv"
cmp "$receipt/expected.csv" "$receipt/native-x64.csv"
cmp "$receipt/expected.csv" "$receipt/independent.csv"
phase=target-lower
if [[ $target == wasm ]]; then
  node "$repo/universal/tools/stage-five-ops-targets.cjs" "$receipt"
else
  emitter="$repo/universal/tools/stage-five-native-seam.py"
  : >"$receipt/combined.s"
  for op in add sub mul and copy constant mixed; do
    python3 "$emitter" "$target" "$receipt/$op.tsv" | sed "s/rattle_scalar/n2_$op/g" >>"$receipt/combined.s"
  done
  sed $'s/^add\t/sub\t/' "$receipt/add.tsv" >"$receipt/mutated-add.tsv"
  # Replace only the add function, with code from the mutated operation.
  python3 "$emitter" "$target" "$receipt/mutated-add.tsv" | sed 's/rattle_scalar/n2_add/g' >"$receipt/mutated-add.s"
  awk '/^n2_add:/{skip=1} /^\.size n2_add,/{skip=0;next} !skip && $0 !~ /n2_add/' "$receipt/combined.s" >>"$receipt/mutated-add.s"
  sed $'s/^add\t/call\t/' "$receipt/add.tsv" >"$receipt/refused.tsv"
  if python3 "$emitter" "$target" "$receipt/refused.tsv" >"$receipt/refused.s" 2>"$receipt/refusal.log"; then exit 2; fi
  [[ ! -s "$receipt/refused.s" ]]
  phase=native-build
  driver="$repo/universal/tools/stage-five-ops-targets.c"
  "$cc" "${flags[@]}" -O2 -std=c17 -Wall -Wextra -Werror -fno-lto -c "$driver" -o "$receipt/driver.o"
  "$cc" "${flags[@]}" -static "$receipt/driver.o" "$receipt/combined.s" -o "$receipt/scalar.elf"
  "$cc" "${flags[@]}" -static "$receipt/driver.o" "$receipt/mutated-add.s" -o "$receipt/mutated.elf"
  for x in scalar mutated; do
    readelf -h "$receipt/$x.elf" >"$receipt/$x.elf-header"
    grep -Eq "Machine:.*$arch" "$receipt/$x.elf-header"
    readelf -l "$receipt/$x.elf" >"$receipt/$x.elf-segments"
    ! grep -w INTERP "$receipt/$x.elf-segments"
  done
  for op in add sub mul and copy constant mixed; do
    "$objdump" -d --disassemble="n2_$op" "$receipt/scalar.elf" >"$receipt/$op.disassembly"
    grep -q "<n2_$op>:" "$receipt/$op.disassembly"
  done
  phase=target-execute
  root=$(mktemp -d /tmp/rattle-n2-execute.XXXXXXXX)
  chmod 0711 "$root"
  for x in scalar mutated; do
    install -m 0555 "$receipt/$x.elf" "$root/$x"
    cmp "$receipt/$x.elf" "$root/$x"
  done
  run() {
    local program=$1
    shift
    local cage=(sudo -n bwrap --unshare-all --unshare-user --uid 65534 --gid 65534 --cap-drop ALL --die-with-parent
                --clearenv --setenv LC_ALL C --setenv HOME /tmp --tmpfs /tmp --dev /dev --chdir /tmp
                --ro-bind "$root/$program" /app)
    if [[ $target == riscv64 ]]; then cage+=(--ro-bind "$qemu" /qemu /qemu /app);
    else cage+=(/app); fi
    (ulimit -f 2048; timeout --kill-after=5s 90s "${cage[@]}" "$@" </dev/null)
  }
  run scalar >"$receipt/observed.csv" 2>"$receipt/target-stderr.txt"
  [[ ! -s "$receipt/target-stderr.txt" ]]
  run scalar smoke >"$receipt/original-add.txt"
  run mutated smoke >"$receipt/mutated-add.txt"
  cmp <(printf '1\n') "$receipt/original-add.txt"
  cmp <(printf '4294967293\n') "$receipt/mutated-add.txt"
fi
phase=exact-oracle
cmp "$receipt/observed.csv" "$receipt/expected.csv"
[[ $(wc -l <"$receipt/observed.csv") == 4265 ]]
sha256sum "$receipt/"{observed.csv,core.mir,fixture.mir} | tee "$receipt/verified-sha256.txt"
printf 'N2 %s (%s): all 29,855 differential outputs across seven sourced streams matched. Mutation/rejection controls verified.\n' "$target" "$kind"
phase=complete
