#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 1 && $1 =~ ^(wasm|arm64|riscv64)$ ]]
target=$1
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-call-target-$target
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "L1 %s phase=%s status=%d\n" "$target" "$phase" "$rc"' EXIT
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
  printf 'target=%s\nexecution=%s\nsource_l1_artifact=17358550384\n' "$target" "$kind"
  uname -sm
  "$cc" --version | sed -n '1p'
  if [[ $target == riscv64 ]]; then "$qemu" --version | sed -n '1p'; fi
} | tee "$receipt/platform.txt"
python3 - "$RUNNER_TEMP/l1-verified.zip" "$receipt" <<'PY'
import hashlib,re,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
s=lambda b:hashlib.sha256(b).hexdigest()
with p.open("rb") as src:
    assert p.stat().st_size==47399 and hashlib.file_digest(src,"sha256").hexdigest()=="b29fdf021d8fa076ebfbdd7d9390007f2b33ac5fcd5ee4997848245fab50b7eb"
with zipfile.ZipFile(p) as z:
    names=z.namelist();assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    records={}
    for row in z.read("products.sha256").decode("ascii").splitlines():
        value,path=row.split("  ",1);n=Path(path).name
        assert n not in records and re.fullmatch(r"[0-9a-f]{64}",value)
        records[n]=value
    for name in ("onecall-fixture.mir","caller.txt","040-scalar.txt","core-add.txt","core-mul.txt","native-x64.txt"):
        info=z.getinfo(name)
        assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<1<<20
        data=z.read(name);assert s(data)==records[name]
        with (o/name).open("xb") as w:w.write(data)
    assert s(z.read("native-x64.txt"))=="cd4520c31e97d2d5f1febe10d7069fdcde9de72e515b53ac33937ba61eba7f27"
PY
python3 "$repo/universal/tools/stage-five-call-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/expected.txt" "$receipt/native-x64.txt"
phase=lower
emit="$repo/universal/tools/stage-five-call-lower.py"
if [[ $target == wasm ]]; then ext=wasm; else ext=s; fi
python3 "$emit" "$target" "$receipt/caller.txt" "$receipt/core-add.txt" "$receipt/040-scalar.txt" "$receipt/call.$ext"
python3 - "$receipt" <<'PY'
from pathlib import Path
import sys,re
p=Path(sys.argv[1]);s=(p/"caller.txt").read_text()
h=lambda name:re.search(r"^Static item ID: (\d+)$",(p/name).read_text(),re.M)[1]
a,b=h("core-add.txt"),h("core-mul.txt")
assert a!=b and s.count("hash: "+a)==1
(p/"wrong-id.txt").write_text(s.replace("hash: "+a,"hash: "+b))
assert "}, []), [" in s
(p/"forbidden-generic.txt").write_text(s.replace("}, []), [","}, [Known(0)]), ["))
PY
for invalid in wrong-id forbidden-generic; do
  if python3 "$emit" "$target" "$receipt/$invalid.txt" "$receipt/core-add.txt" "$receipt/040-scalar.txt" "$receipt/refused-$invalid.$ext" 2>"$receipt/$invalid.rejection"; then exit 2; fi
  [[ ! -e "$receipt/refused-$invalid.$ext" ]]
done
if python3 "$emit" "$target" "$receipt/caller.txt" "$receipt/core-mul.txt" "$receipt/040-scalar.txt" "$receipt/refused-wrong-core.$ext" 2>"$receipt/wrong-core.rejection"; then exit 2; fi
[[ ! -e "$receipt/refused-wrong-core.$ext" ]]
if [[ $target == wasm ]]; then
  node "$repo/universal/tools/stage-five-call-targets.cjs" "$receipt"
else
  phase=target-link
  "$cc" "${flags[@]}" -O2 -std=c17 -Wall -Wextra -Werror -static \
     "$repo/universal/tools/stage-five-call-targets.c" "$receipt/call.s" -o "$receipt/call.elf"
  readelf -h "$receipt/call.elf" >"$receipt/call.elf-header"
  grep -Eq "Machine:.*$arch" "$receipt/call.elf-header"
  readelf -l "$receipt/call.elf" >"$receipt/call.elf-segments"
  ! grep -w INTERP "$receipt/call.elf-segments"
  "$objdump" -d --disassemble=l1_invoke "$receipt/call.elf" >"$receipt/caller.disassembly"
  "$objdump" -d --disassemble=l1_add_leaf "$receipt/call.elf" >"$receipt/leaf.disassembly"
  grep -E '(<l1_invoke>:|\b(bl|jal)\b.*<l1_add_leaf>)' "$receipt/caller.disassembly"
  grep -Eq '\b(bl|jal)\b.*<l1_add_leaf>' "$receipt/caller.disassembly"
  grep -Eq '\b(add|addw)\b' "$receipt/leaf.disassembly"
  phase=execute
  root=$(mktemp -d /tmp/rattle-l1-execute.XXXXXXXX)
  chmod 0711 "$root"
  install -m 0555 "$receipt/call.elf" "$root/app";cmp "$receipt/call.elf" "$root/app"
  run() {
    local cage=(sudo -n bwrap --unshare-all --unshare-user --uid 65534 --gid 65534 --cap-drop ALL --die-with-parent
                --clearenv --setenv LC_ALL C --setenv HOME /tmp --tmpfs /tmp --dev /dev --chdir /tmp
                --ro-bind "$root/app" /app)
    if [[ $target == riscv64 ]]; then cage+=(--ro-bind "$qemu" /qemu /qemu /app);
    else cage+=(/app); fi
    (ulimit -f 2048; timeout --kill-after=5s 90s "${cage[@]}" "$@" </dev/null)
  }
  run >"$receipt/observed.txt" 2>"$receipt/target-stderr.txt"
  [[ ! -s "$receipt/target-stderr.txt" ]]
  run smoke >"$receipt/overflow-smoke.txt"
  cmp <(printf '1\n') "$receipt/overflow-smoke.txt"
fi
phase=exact-oracle
cmp "$receipt/observed.txt" "$receipt/expected.txt"
[[ $(wc -l <"$receipt/observed.txt") == 4265 ]]
sha256sum "$receipt/"{observed.txt,onecall-fixture.mir,caller.txt,core-add.txt} "$receipt/call.$ext" | tee "$receipt/verified-sha256.txt"
printf 'L1 %s (%s): 4,265 direct static-call cases matched. Wrong core identity and generic calls rejected.\n' "$target" "$kind"
phase=complete
