#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 1 && $1 =~ ^(arm64|riscv64)$ ]]
target=$1
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-native-seam-$target
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "N1 %s phase=%s status=%d\n" "$target" "$phase" "$rc"' EXIT
if [[ $target == arm64 ]]; then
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
  printf 'target=%s\nexecution=%s\nsource_w1_artifact=17356952268\n' "$target" "$kind"
  uname -sm
  "$cc" --version | sed -n '1p'
  if [[ $target == riscv64 ]]; then "$qemu" --version | sed -n '1p'; fi
} | tee "$receipt/platform.txt"
python3 - "$RUNNER_TEMP/w1-verified.zip" "$receipt" <<'PY'
import hashlib,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
with p.open('rb') as f:
 assert p.stat().st_size==1296451
 assert hashlib.file_digest(f,'sha256').hexdigest()=='62d007dab8220f37ebeca36d21815e9721d2f95b6d6a48b51f7d6ffc32f22b26'
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None and z.read('terminal.tsv')==b'complete\t0\n'
 out=z.read('native-observed.txt')
 assert out==z.read('wasm-observed.txt')==z.read('expected.txt') and len(out.splitlines())==65585
 assert hashlib.sha256(out).hexdigest()=='330b071822505abc57d2f7ea75a463c6e24426597a7fe732df3ed20e495a91a4'
 mir=z.read('generated-fixture.mir')
 assert hashlib.sha256(mir).hexdigest()=='e05182069a82ce07f5d1a5175835772c83c731665d91c930bce8c8fbe1880f35'
 ir=z.read('actual-mir.tsv')
 assert ir==b'rattle-wasm-i32-v1\t2\t9\nxor\t2\tl0\tl1\nreturn\tl2\n'
 for name,data in [('native-x64.txt',out),('generated-fixture.mir',mir),('actual-mir.tsv',ir)]:
  with (o/name).open('xb') as w:w.write(data)
PY
phase=lower
emitter="$repo/universal/tools/stage-five-native-seam.py"
python3 "$emitter" "$target" "$receipt/actual-mir.tsv" >"$receipt/scalar.s"
sed $'s/^xor\t/and\t/' "$receipt/actual-mir.tsv" >"$receipt/changed.tsv"
python3 "$emitter" "$target" "$receipt/changed.tsv" >"$receipt/changed.s"
! cmp -s "$receipt/scalar.s" "$receipt/changed.s"
sed $'s/^xor\t/call\t/' "$receipt/actual-mir.tsv" >"$receipt/unsupported.tsv"
if python3 "$emitter" "$target" "$receipt/unsupported.tsv" >"$receipt/refused.s" 2>"$receipt/refusal.log"; then
  echo "Unexpected unsupported-op acceptance" >&2; exit 1
fi
[[ ! -s "$receipt/refused.s" ]]
phase=target-link
driver="$repo/universal/tools/stage-five-native-driver.c"
"$cc" "${flags[@]}" -O2 -std=c17 -Wall -Wextra -Werror -fno-lto -c "$driver" -o "$receipt/driver.o"
for source in scalar changed; do
  "$cc" "${flags[@]}" -c "$receipt/$source.s" -o "$receipt/$source.o"
  "$cc" "${flags[@]}" -static "$receipt/driver.o" "$receipt/$source.o" -o "$receipt/$source.elf"
  readelf -h "$receipt/$source.elf" >"$receipt/$source.elf-header"
  grep -Eq "Machine:.*$arch" "$receipt/$source.elf-header"
  readelf -l "$receipt/$source.elf" >"$receipt/$source.elf-segments"
  ! grep -w INTERP "$receipt/$source.elf-segments"
  "$objdump" -d --disassemble=rattle_scalar "$receipt/$source.elf" >"$receipt/$source.disassembly"
  grep -q '<rattle_scalar>:' "$receipt/$source.disassembly"
done
if [[ $target == arm64 ]]; then grep -qw eor "$receipt/scalar.disassembly"; grep -qw and "$receipt/changed.disassembly";
else grep -qw xor "$receipt/scalar.disassembly"; grep -qw and "$receipt/changed.disassembly"; fi
phase=target-execute
root=$(mktemp -d /tmp/rattle-n1-execute.XXXXXXXX)
chmod 0711 "$root"
install -m 0555 "$receipt/scalar.elf" "$root/app"
install -m 0555 "$receipt/changed.elf" "$root/changed"
cmp "$receipt/scalar.elf" "$root/app";cmp "$receipt/changed.elf" "$root/changed"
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
run app >"$receipt/target-stdout.txt" 2>"$receipt/target-stderr.txt"
[[ ! -s "$receipt/target-stderr.txt" && $(wc -l <"$receipt/target-stdout.txt") == 65585 ]]
cmp "$receipt/native-x64.txt" "$receipt/target-stdout.txt"
run app smoke >"$receipt/original-smoke.txt"
run changed smoke >"$receipt/changed-smoke.txt"
cmp <(printf '1\n') "$receipt/original-smoke.txt"
cmp <(printf '2\n') "$receipt/changed-smoke.txt"
sha256sum "$receipt/"{generated-fixture.mir,actual-mir.tsv,scalar.s,scalar.o,scalar.elf,target-stdout.txt} | tee "$receipt/products.sha256"
printf 'N1 target %s (%s): matched 65,585 real W1 cases byte for byte. Changed-op and unsupported-op controls passed.\n' "$target" "$kind"
phase=complete
