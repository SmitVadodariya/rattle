#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 1 && $1 =~ ^(wasm|arm64|riscv64)$ ]]
target=$1
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-branch-target-$target
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "C1 %s phase=%s status=%d\n" "$target" "$phase" "$rc"' EXIT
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
  printf 'target=%s\nexecution=%s\nsource_c1_artifact=17357293358\n' "$target" "$kind"
  uname -sm
  "$cc" --version | sed -n '1p'
  if [[ $target == riscv64 ]]; then "$qemu" --version | sed -n '1p'; fi
} | tee "$receipt/platform.txt"
python3 - "$RUNNER_TEMP/c1-verified.zip" "$receipt" <<'PY'
import hashlib,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
s=lambda b:hashlib.sha256(b).hexdigest()
with p.open("rb") as src:
    assert p.stat().st_size==6391 and hashlib.file_digest(src,"sha256").hexdigest()=="aa31ae9a0d1b20fab155ba31a331a3befe4c32caa04ef17d6900508f050ea16a"
with zipfile.ZipFile(p) as z:
    names=z.namelist();assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    for name in ("branch-fixture.mir","choose.mir.txt","trap_probe.mir.txt","native-x64.txt","trap-execution.txt"):
        info=z.getinfo(name)
        assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<1<<20
        with (o/name).open("xb") as w:w.write(z.read(name))
    assert s(z.read("native-x64.txt"))=="cc0107975ceab3625c097bde220020b53a1b1506d7cacfdec28613b78f952ef4"
    assert b"0:Unreachable\n" in z.read("trap_probe.mir.txt")
    assert z.read("trap-execution.txt")==b"native_user_abort_shell_status=132 stdout_bytes=0\n"
PY
python3 "$repo/universal/tools/stage-five-branch-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/expected.txt" "$receipt/native-x64.txt"
phase=lower
emit="$repo/universal/tools/stage-five-branch-lower.py"
if [[ $target == wasm ]]; then ext=wasm; else ext=s; fi
python3 "$emit" "$target" "$receipt/choose.mir.txt" "$receipt/choose.$ext"
python3 "$emit" "$target" "$receipt/choose.mir.txt" "$receipt/swap.$ext" swap-arms
! cmp -s "$receipt/choose.$ext" "$receipt/swap.$ext"
# Rename the other symbol only for the test so that failure must come from real
# unsupported call/unreachable control, not the public symbol allowlist.
sed 's/branchfixture::trap_probe/branchfixture::choose/' "$receipt/trap_probe.mir.txt" >"$receipt/trap-with-admitted-name.txt"
if python3 "$emit" "$target" "$receipt/trap-with-admitted-name.txt" "$receipt/refused.$ext" 2>"$receipt/refusal.log"; then exit 2; fi
[[ ! -e "$receipt/refused.$ext" ]]
if [[ $target == wasm ]]; then
  node "$repo/universal/tools/stage-five-branch-targets.cjs" "$receipt"
else
  phase=target-link
  for variant in choose swap; do
    "$cc" "${flags[@]}" -O2 -std=c17 -Wall -Wextra -Werror -static \
       "$repo/universal/tools/stage-five-branch-targets.c" "$receipt/$variant.s" -o "$receipt/$variant.elf"
    readelf -h "$receipt/$variant.elf" >"$receipt/$variant.elf-header"
    grep -Eq "Machine:.*$arch" "$receipt/$variant.elf-header"
    readelf -l "$receipt/$variant.elf" >"$receipt/$variant.elf-segments"
    ! grep -w INTERP "$receipt/$variant.elf-segments"
    "$objdump" -d --disassemble=c1_choose "$receipt/$variant.elf" >"$receipt/$variant.disassembly"
    grep -q '<c1_choose>:' "$receipt/$variant.disassembly"
  done
  if [[ $target == arm64 ]]; then grep -F 'b.ne' "$receipt/choose.disassembly"; else grep -w bne "$receipt/choose.disassembly"; fi
  phase=execute
  root=$(mktemp -d /tmp/rattle-c1-execute.XXXXXXXX)
  chmod 0711 "$root"
  for x in choose swap; do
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
  run choose >"$receipt/observed.txt" 2>"$receipt/target-stderr.txt"
  [[ ! -s "$receipt/target-stderr.txt" ]]
  run choose smoke >"$receipt/original-arm.txt"
  run swap smoke >"$receipt/swapped-arm.txt"
  cmp <(printf '2779096485\n') "$receipt/original-arm.txt"
  cmp <(printf '2147483649\n') "$receipt/swapped-arm.txt"
fi
phase=exact-oracle
cmp "$receipt/observed.txt" "$receipt/expected.txt"
[[ $(grep -c '^2779096485$' "$receipt/observed.txt") == 2061 ]]
[[ $(grep -c '^2147483649$' "$receipt/observed.txt") == 2204 ]]
sha256sum "$receipt/"{observed.txt,branch-fixture.mir,choose.mir.txt} "$receipt/choose.$ext" | tee "$receipt/verified-sha256.txt"
printf 'C1 %s (%s): 4,265 compiler-origin equality cases passed both target branches; real native abort MIR rejected.\n' "$target" "$kind"
phase=complete
