#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 1 && $1 =~ ^(wasm|arm64|riscv64)$ ]]
target=$1
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-040-pair-target-$target
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "L2 %s phase=%s status=%d\n" "$target" "$phase" "$rc"' EXIT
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
  printf 'target=%s\nexecution=%s\nsource_l1_artifact=17358550384\noriginal_native_artifact=17357225773\n' "$target" "$kind"
  uname -sm
  "$cc" --version | sed -n '1p'
  if [[ $target == riscv64 ]]; then "$qemu" --version | sed -n '1p'; fi
} | tee "$receipt/platform.txt"
python3 - "$RUNNER_TEMP/l1-verified.zip" "$RUNNER_TEMP/040-verified.zip" "$receipt" <<'PY'
import hashlib,stat,sys,zipfile
from pathlib import Path
l1,native,o=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(p,n,d):
    with p.open("rb") as f:assert p.stat().st_size==n and hashlib.file_digest(f,"sha256").hexdigest()==d
def checked(z,name,expected):
    i=z.getinfo(name)
    assert not i.is_dir() and not stat.S_ISLNK(i.external_attr>>16) and 0<i.file_size<1<<20
    data=z.read(i);assert sha(data)==expected
    with (o/name).open("xb") as out:out.write(data)
    return data
exact(l1,47399,"b29fdf021d8fa076ebfbdd7d9390007f2b33ac5fcd5ee4997848245fab50b7eb")
exact(native,726741,"5863d0601d2fee19056e1b2b02a660d8402a5202e5f332ae65abb4f2e8087861")
with zipfile.ZipFile(l1) as z:
    names=z.namelist();assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    checked(z,"040-scalar.txt","8d95201437dbc9a8075525cbf1142f3b9a9fea8c54e0eaf021ae18bff401292a")
    checked(z,"core-add.txt","9ae92af3e9660622a24cfaedf9be702d8c3ca9ca2f0a6cc9701eddfc052a8b48")
    checked(z,"core-mul.txt","a06c6477bcdf2e5c59776f1f78751f59ca8ebbe4828fb5d61e593bf583a6d127")
with zipfile.ZipFile(native) as z:
    names=z.namelist();assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    assert z.read("observed.stderr")==b"" and z.read("execution.txt")==b"exit=0 stdout_lines=65585 stderr_bytes=0\n"
    checked(z,"scalar040.mir","d32f93e4d611909b1d3b660e58325ad63830408896f85f34b255e75f392eca33")
    v=checked(z,"observed.txt","9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da")
    assert z.read("expected.txt")==v and len(v.splitlines())==65585
    (o/"native-x64.txt").write_bytes(v)
    (o/"observed.txt").unlink() # reserved for the independently executed target
PY
python3 "$repo/universal/tools/stage-five-040-pair-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/expected.txt" "$receipt/native-x64.txt"
phase=lower
emit="$repo/universal/tools/stage-five-040-pair-lower.py"
if [[ $target == wasm ]]; then ext=wasm; else ext=s; fi
python3 "$emit" "$target" "$receipt/040-scalar.txt" "$receipt/core-add.txt" "$receipt/core-mul.txt" "$receipt/scalar.$ext"
python3 - "$receipt" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=(p/"040-scalar.txt").read_text();m=(p/"core-mul.txt").read_text()
assert s.count("[Copy(3), Copy(1)]")==1 and m.count("Mul(Wrapping)")==1
(p/"wrong-dependency.txt").write_text(s.replace("[Copy(3), Copy(1)]","[Copy(0), Copy(1)]"))
(p/"reversed-identities.txt").write_text(s.replace("9782134879525959944","placeholder").replace("11887117572019382255","9782134879525959944").replace("placeholder","11887117572019382255"))
(p/"false-mul.txt").write_text(m.replace("Mul(Wrapping)","Add(Wrapping)"))
PY
for invalid in wrong-dependency reversed-identities; do
  if python3 "$emit" "$target" "$receipt/$invalid.txt" "$receipt/core-add.txt" "$receipt/core-mul.txt" "$receipt/refused-$invalid.$ext" 2>"$receipt/$invalid.rejection"; then exit 2; fi
  [[ ! -e "$receipt/refused-$invalid.$ext" ]]
done
if python3 "$emit" "$target" "$receipt/040-scalar.txt" "$receipt/core-add.txt" "$receipt/false-mul.txt" "$receipt/refused-false-mul.$ext" 2>"$receipt/false-mul.rejection"; then exit 2; fi
[[ ! -e "$receipt/refused-false-mul.$ext" ]]
if [[ $target == wasm ]]; then
  node "$repo/universal/tools/stage-five-040-pair-targets.cjs" "$receipt"
else
  phase=target-link
  "$cc" "${flags[@]}" -O2 -std=c17 -Wall -Wextra -Werror -static \
     "$repo/universal/tools/stage-five-040-pair-targets.c" "$receipt/scalar.s" -o "$receipt/scalar.elf"
  readelf -h "$receipt/scalar.elf" >"$receipt/scalar.elf-header"
  grep -Eq "Machine:.*$arch" "$receipt/scalar.elf-header"
  readelf -l "$receipt/scalar.elf" >"$receipt/scalar.elf-segments"
  ! grep -w INTERP "$receipt/scalar.elf-segments"
  "$objdump" -d --disassemble=l2_scalar "$receipt/scalar.elf" >"$receipt/caller.disassembly"
  grep -E '\b(bl|jal)\b.*<l2_(add|mul)_leaf>' "$receipt/caller.disassembly" | tee "$receipt/call-order.txt"
  [[ $(wc -l <"$receipt/call-order.txt") == 2 ]]
  sed -n '1p' "$receipt/call-order.txt" | grep -F '<l2_add_leaf>'
  sed -n '2p' "$receipt/call-order.txt" | grep -F '<l2_mul_leaf>'
  for op in add mul; do
    "$objdump" -d --disassemble="l2_${op}_leaf" "$receipt/scalar.elf" >"$receipt/$op.disassembly"
    grep -Eq "\b${op}w?\b" "$receipt/$op.disassembly"
  done
  phase=execute
  root=$(mktemp -d /tmp/rattle-l2-execute.XXXXXXXX)
  chmod 0711 "$root"
  install -m 0555 "$receipt/scalar.elf" "$root/app";cmp "$receipt/scalar.elf" "$root/app"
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
  cmp <(printf '2\n') "$receipt/overflow-smoke.txt"
fi
phase=exact-oracle
cmp "$receipt/observed.txt" "$receipt/expected.txt"
[[ $(wc -l <"$receipt/observed.txt") == 65585 ]]
sha256sum "$receipt/"{observed.txt,scalar040.mir,040-scalar.txt,core-add.txt,core-mul.txt} "$receipt/scalar.$ext" | tee "$receipt/verified-sha256.txt"
printf 'L2 %s (%s): all 65,585 original scalar040 cases passed exact two-leaf call replay. Top-level 040 was not lowered.\n' "$target" "$kind"
phase=complete
