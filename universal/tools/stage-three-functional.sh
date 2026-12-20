#!/usr/bin/env bash
# Run the accepted Stage 3 dev compiler on pinned ordinary upstream examples.
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 1 && -f $1 && ! -L $1 && -n $RUNNER_TEMP ]]
repo=$(git rev-parse --show-toplevel)
upstream=3237c1496bb7566637d2bacf51c67d8c984d4e56
receipt=$RUNNER_TEMP/stage3-functional-receipts
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; if ((rc)); then printf "Stage 3 functional failed: phase=%s status=%d\n" "$phase" "$rc" >&2; fi' EXIT
[[ $(git -C "$repo" rev-parse HEAD) == "$GITHUB_SHA" ]]
git -C "$repo" diff --no-ext-diff --exit-code "$upstream" -- antt rattle x86-model
grep -qw avx2 /proc/cpuinfo
top=$(mktemp -d /tmp/rattle-public-stage3.XXXXXXXX)
git -C "$repo" archive --format=tar "$upstream" rattle | tar -x --no-same-owner -C "$top"
chmod 0755 "$top"
[[ ! -e $top/.git && ! -e $top/rattle/.git ]]
install -d -m 0755 "$top/rattle/build" "$top/rattle/build/validated-input"
install -d -m 0777 "$top/rattle/build/stage3"
python3 "$repo/universal/tools/stage-three-functional.py" "$1" "$top/rattle/build/validated-input" | tee "$receipt/transport.txt"
cd "$top/rattle"
echo 'cb4b3a4d23843f121cf3830d23f0e2d4741e16a2' | grep -Fx "$(git hash-object tests/main/alias.rt)"
echo '451105cfc2ee70a9893e1f48528f733f87756686' | grep -Fx "$(git hash-object tests/main/unit.rt)"
sha256sum tests/main/{alias,unit}.rt >"$receipt/fixtures.sha256"
compiler=build/validated-input/rattle-stage3
compiled=build/stage3
export RUN_UNDER="bash $repo/universal/tools/stage-three-cage.sh"
source bootstrap/steps.sh
check_output() {
  [[ -f $1 && ! -L $1 && -s $1 && $(stat -c %h "$1") == 1 ]]
}
phase=core
for kind in interface codegen-interface object; do
  source_step "$compiler" "$compiled" library/core "$kind"
  check_output "$compiled/core.$kind"
done
# Bubblewrap's unprivileged setup must be able to traverse the bind source.
# Keep CI receipts private; only the individual public test ELF leaves it.
exec_dir=$(mktemp -d /tmp/rattle-functional-exec.XXXXXXXX)
[[ $exec_dir =~ ^/tmp/rattle-functional-exec\.[A-Za-z0-9]{8}$ && -O $exec_dir && ! -L $exec_dir ]]
chmod 0711 "$exec_dir"
printf 'fixture\texpected_exit\tobserved_exit\tstdout_bytes\tstderr_bytes\n' >"$receipt/results.tsv"
for name in alias unit; do
  phase=$name-compile
  step "$compiler" "$compiled" "$name" object --baseline \
    --interface "$compiled/core.interface" --codegen-interface "$compiled/core.codegen-interface" \
    "tests/main/$name.rt"
  check_output "$compiled/$name.object"
  phase=$name-link
  step "$compiler" "$compiled" "$name" link --unproved "$compiled/core.object" "$compiled/$name.object"
  check_output "$compiled/$name.link"
  install -m 0555 "$compiled/$name.link" "$receipt/$name.elf"
  phase=$name-run
  readelf -h "$receipt/$name.elf" >"$receipt/$name.elf-header.txt"
  grep -Eq 'Machine:.*(X86-64|x86-64)' "$receipt/$name.elf-header.txt"
  sha256sum "$receipt/$name.elf" | sed "s|$receipt/||" >>"$receipt/programs.sha256"
  executable=$exec_dir/$name.elf
  install -m 0555 "$receipt/$name.elf" "$executable"
  check_output "$executable"
  cmp -- "$receipt/$name.elf" "$executable"
  expected=0; if [[ $name == alias ]]; then expected=7; fi
  rc=0
  timeout --kill-after=5s 45s sudo -n bwrap --unshare-all --unshare-user \
    --uid 65534 --gid 65534 --cap-drop ALL --die-with-parent --clearenv \
    --setenv LC_ALL C --setenv HOME /tmp --tmpfs /tmp --dev /dev \
    --ro-bind "$executable" /app --chdir /tmp /app \
    </dev/null >"$receipt/$name.stdout" 2>"$receipt/$name.stderr" || rc=$?
  printf '%s\t%d\t%d\t%d\t%d\n' "$name" "$expected" "$rc" \
    "$(wc -c <"$receipt/$name.stdout")" "$(wc -c <"$receipt/$name.stderr")" | tee -a "$receipt/results.tsv"
  [[ $rc == "$expected" && ! -s $receipt/$name.stdout && ! -s $receipt/$name.stderr ]]
done
phase=complete
echo 'Exact Stage 3 compiler produced two x86-64 ELFs with independently expected exits 7 and 0.'
echo 'This is an unproved behavioral check, not an O3 build or a fixed-point or proof result.'
