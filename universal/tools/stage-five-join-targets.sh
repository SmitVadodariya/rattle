#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 1 && $1 =~ ^(wasm|arm64|riscv64)$ ]]
target=$1
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-join-target-$target
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "C2 %s phase=%s status=%d\n" "$target" "$phase" "$rc"' EXIT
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
  printf 'target=%s\nexecution=%s\nsource_c2_artifact=17357673111\n' "$target" "$kind"
  uname -sm
  "$cc" --version | sed -n '1p'
  if [[ $target == riscv64 ]]; then "$qemu" --version | sed -n '1p'; fi
} | tee "$receipt/platform.txt"
python3 - "$RUNNER_TEMP/c2-verified.zip" "$receipt" <<'PY'
import hashlib,re,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
s=lambda b:hashlib.sha256(b).hexdigest()
with p.open("rb") as src:
    assert p.stat().st_size==45885 and hashlib.file_digest(src,"sha256").hexdigest()=="348a2e59a97910f83c45775bfcfce5ee6be758dbe9feea4d0f338c0cb3ebd46a"
with zipfile.ZipFile(p) as z:
    names=z.namelist();assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    records={}
    for row in z.read("products.sha256").decode("ascii").splitlines():
        value,path=row.split("  ",1);n=Path(path).name
        assert n not in records and re.fullmatch(r"[0-9a-f]{64}",value)
        records[n]=value
    for name in ("join-fixture.mir","join.mir.txt","native-x64.txt"):
        info=z.getinfo(name)
        assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<1<<20
        data=z.read(name);assert s(data)==records[name]
        with (o/name).open("xb") as w:w.write(data)
    assert s(z.read("native-x64.txt"))=="72a82a520f9f63c37260ce51598ed1259bf04d54770fe2aef45b6c820e1457a2"
PY
python3 "$repo/universal/tools/stage-five-join-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/expected.txt" "$receipt/native-x64.txt"
phase=lower
emit="$repo/universal/tools/stage-five-join-lower.py"
if [[ $target == wasm ]]; then ext=wasm; else ext=s; fi
python3 "$emit" "$target" "$receipt/join.mir.txt" "$receipt/join.$ext"
python3 "$emit" "$target" "$receipt/join.mir.txt" "$receipt/swap.$ext" swap-predecessors
! cmp -s "$receipt/join.$ext" "$receipt/swap.$ext"
python3 - "$receipt/join.mir.txt" "$receipt/removed-predecessor.txt" "$receipt/call-injected.txt" "$receipt/one-arm-read.txt" <<'PY'
from pathlib import Path
import sys
a,b,c,z=map(Path,sys.argv[1:])
rows=a.read_text().splitlines()
i=rows.index("0:EndCond")
assert rows[i-1].startswith("1:Assign")
b.write_text("\n".join(rows[:i-1]+rows[i:])+"\n")
d=rows.copy();d[i-1]="1:Call(2, Function(ItemId { hash: 12 }, []), [])"
c.write_text("\n".join(d)+"\n")
assert rows[i+1].startswith("0:Assign") and "Copy(3)" in rows[i+1]
e=rows.copy();e[i+1]=e[i+1].replace("Copy(3)","Copy(5)")
z.write_text("\n".join(e)+"\n")
PY
for invalid in removed-predecessor call-injected one-arm-read; do
  if python3 "$emit" "$target" "$receipt/$invalid.txt" "$receipt/refused-$invalid.$ext" 2>"$receipt/$invalid.rejection"; then exit 2; fi
  [[ ! -e "$receipt/refused-$invalid.$ext" ]]
done
if [[ $target == wasm ]]; then
  node "$repo/universal/tools/stage-five-join-targets.cjs" "$receipt"
else
  phase=target-link
  for variant in join swap; do
    "$cc" "${flags[@]}" -O2 -std=c17 -Wall -Wextra -Werror -static \
       "$repo/universal/tools/stage-five-join-targets.c" "$receipt/$variant.s" -o "$receipt/$variant.elf"
    readelf -h "$receipt/$variant.elf" >"$receipt/$variant.elf-header"
    grep -Eq "Machine:.*$arch" "$receipt/$variant.elf-header"
    readelf -l "$receipt/$variant.elf" >"$receipt/$variant.elf-segments"
    ! grep -w INTERP "$receipt/$variant.elf-segments"
    "$objdump" -d --disassemble=c2_join "$receipt/$variant.elf" >"$receipt/$variant.disassembly"
    grep -q '<c2_join>:' "$receipt/$variant.disassembly"
  done
  if [[ $target == arm64 ]]; then grep -w cbz "$receipt/join.disassembly"; else grep -w beqz "$receipt/join.disassembly"; fi
  phase=execute
  root=$(mktemp -d /tmp/rattle-c2-execute.XXXXXXXX)
  chmod 0711 "$root"
  for x in join swap; do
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
  run join >"$receipt/observed.txt" 2>"$receipt/target-stderr.txt"
  [[ ! -s "$receipt/target-stderr.txt" ]]
  run join smoke >"$receipt/original-join.txt"
  run swap smoke >"$receipt/swapped-join.txt"
  cmp <(printf '2471992286\n') "$receipt/original-join.txt"
  cmp <(printf '324508639\n') "$receipt/swapped-join.txt"
fi
phase=exact-oracle
cmp "$receipt/observed.txt" "$receipt/expected.txt"
python3 - "$receipt/observed.txt" <<'PY'
from pathlib import Path
import sys
y=[int(x) for x in Path(sys.argv[1]).read_text().splitlines()]
assert len(y)==4265 and sum(v>=2**31 for v in y)==2061
PY
sha256sum "$receipt/"{observed.txt,join-fixture.mir,join.mir.txt} "$receipt/join.$ext" | tee "$receipt/verified-sha256.txt"
printf 'C2 %s (%s): all 4,265 compiler-origin branch joins matched, unsupported effects and missing predecessor rejected.\n' "$target" "$kind"
phase=complete
