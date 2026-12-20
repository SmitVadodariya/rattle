#!/usr/bin/env bash
# Exact public 040 with accepted Stage 5. No fixture rewriting or reference-driver fallback.
set -Eeuo pipefail
umask 022
export LC_ALL=C
repo=$(git rev-parse --show-toplevel)
up=3237c1496bb7566637d2bacf51c67d8c984d4e56
fixture_ref=07bbbade47e6eb8d4cb93ab6f7f0884894d52ccc
want=9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da
receipt=$RUNNER_TEMP/stage5-scalar040
install -d -m 0700 "$receipt"
phase=preflight
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "040 terminal phase=%s status=%d\n" "$phase" "$rc"' EXIT
[[ $(uname -sm) == 'Linux x86_64' && $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
grep -qw avx2 /proc/cpuinfo
git diff --no-ext-diff --exit-code "$up" -- antt rattle x86-model
{
   printf 'upstream\t%s\nfixture\t%s\ncompiler_artifact\t17356074679\ncore_artifact\t17355488934\nbody_artifact\t17356094017\nfirst_o3_shard\t17356765772\n' "$up" "$fixture_ref"
   uname -sm
   free -b
   python3 --version
   node --version
} | tee "$receipt/provenance.tsv"
top=$(mktemp -d /tmp/rattle-public-stage3.XXXXXXXX)
chmod 0755 "$top"
git archive --format=tar "$up" rattle | tar -x --no-same-owner -C "$top"
[[ ! -e $top/.git && ! -e $top/rattle/.git ]]
install -d -m 0755 "$top/rattle/build/"{validated-input,scalar040}
install -d -m 0777 "$top/rattle/build/stage3"
stage=build/stage3
source_file=build/scalar040/main.rt
git show "$fixture_ref:universal/fixtures/scalar/src/main.rt" >"$top/rattle/$source_file"
git show "$fixture_ref:universal/research/040-compare-scalar.cjs" >"$receipt/comparator.cjs"
[[ $(git hash-object "$top/rattle/$source_file") == 7f19baf6d8986971c676b373fc33724af2e08752 ]]
[[ $(git hash-object "$receipt/comparator.cjs") == 3968277ae53488871cc48d642071019df7316abe ]]
sha256sum "$top/rattle/$source_file" "$receipt/comparator.cjs" >"$receipt/source-and-oracle.sha256"
cp -p "$top/rattle/$source_file" "$receipt/original-main.rt"
cd "$top/rattle"
source bootstrap/steps.sh
phase=checkpoint
tool=$repo/universal/tools/stage-five-scalar040-inputs.py
transport=$repo/universal/tools/stage-three-transport.py
python3 "$tool" binary "$RUNNER_TEMP/stage5-accepted.zip" build/validated-input
core=$(mktemp -d "$RUNNER_TEMP/040-core.XXXXXXXX")
bodies=$(mktemp -d "$RUNNER_TEMP/040-bodies.XXXXXXXX")
outer=$(mktemp -d "$RUNNER_TEMP/040-opt-wrapper.XXXXXXXX")
objects=$(mktemp -d "$RUNNER_TEMP/040-opt-objects.XXXXXXXX")
python3 "$repo/universal/tools/stage-five-core-input.py" core "$RUNNER_TEMP/stage5-core.zip" "$core"
mapfile -t crates_list < <(crates compiler/cli/rattle)
[[ ${#crates_list[@]} == 209 && $(printf '%s\n' "${crates_list[@]}" | sha256sum | cut -d' ' -f1) == a1f3770a45eff1660c94515c87435c92daf84ee9232dee449a1c11f496b4edcc ]]
all=()
for pkg in "${crates_list[@]}"; do
 n=$(name "$pkg"); all+=("$n.bodies" "$n.interface" "$n.codegen-interface")
done
STAGE5_BODY_RUN=50602251255 STAGE5_BODY_COMMIT=eb01726233d904b57a9addeb112c1d88dd016143 \
STAGE5_BODY_OUTER=93c5e684f1900a0dd3718b2448d26cbc4fa482d4cd3c13175dfb6ad224245332 \
STAGE5_BODY_INNER=f08e0e149559b2c6545ffdfe057d0f39c08f0131018def908632e81c709acb4d STAGE5_BODY_BYTES=40881100 \
 python3 "$repo/universal/tools/stage-five-previous.py" "$RUNNER_TEMP/stage5-bodies.zip" "$RUNNER_TEMP/040-checked-bodies.zip" "$bodies" "$transport" "${all[@]}"
python3 "$tool" objects "$RUNNER_TEMP/stage5-opt1.zip" "$outer"
object_names=()
for pkg in "${crates_list[@]:1:10}"; do object_names+=("$(name "$pkg").object"); done
GITHUB_RUN_ID=50602554108 GITHUB_SHA=27e7a629afb59a87d4d81f37aef1a29c591b58d6 \
 python3 "$transport" restore "$objects" "$outer/opt-1.zip" opt-1 "$(cat "$outer/opt-1.sha256")" "${object_names[@]}"
# Only seven libraries are actually staged. All are from the accepted tree.
readonly libs=(core os access global alloc heap std)
opts=()
links=()
# Put dependencies outside the writable stage; the caged compiler only reads them.
install -d -m 0755 build/libraries
for n in "${libs[@]}"; do
 for kind in interface codegen-interface; do
  install -m 0444 "$bodies/$n.$kind" "build/libraries/$n.$kind"
  if [[ $n == core || $n == std ]]; then opts+=("--$kind" "build/libraries/$n.$kind"); fi
 done
 if [[ $n == core ]]; then obj="$core/$n.object"; else obj="$objects/$n.object"; fi
 install -m 0444 "$obj" "build/libraries/$n.object"
 links+=("build/libraries/$n.object")
done
(
 cd build/libraries
 grep -E '  (core|os|access|global|alloc|heap|std)\.(interface|codegen-interface|object)$' ../validated-input/product-tree.sha256 >"$receipt/library-inputs.sha256"
 [[ $(wc -l <"$receipt/library-inputs.sha256") == 21 ]]
 sha256sum --check "$receipt/library-inputs.sha256"
)
python3 - "$receipt/expected.txt" <<'PY'
import sys
edge = (0, 1, 2, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff)
word = 1<<32
state = 39
with open(sys.argv[1],"x",encoding="ascii",newline="\n") as out:
    for a in edge:
        for b in edge:
            out.write(f"{((a+b)*b) % word}\n")
    for _ in range(65536):
        a = (state*1664525+1013904223) % word
        state = (a*1664525+1013904223) % word
        out.write(f"{((a+state)*state) % word}\n")
PY
[[ $(wc -l <"$receipt/expected.txt") == 65585 ]]
printf '%s  %s\n' "$want" "$receipt/expected.txt" | sha256sum --check
node "$receipt/comparator.cjs" "$receipt/expected.txt"
export RUN_UNDER="bash $repo/universal/tools/stage-three-cage.sh"
compiler=build/validated-input/rattle-stage5
phase=original-compile
/usr/bin/time -f 'elapsed=%e peak_rss_kib=%M exit=%x' -o "$receipt/compile.time" \
 timeout --kill-after=30s 100m bash -c 'set -Eeuo pipefail; source bootstrap/steps.sh; step "$@"' \
 _ "$compiler" "$stage" scalar040 object --baseline "${opts[@]}" "$source_file" >"$receipt/compile.stdout" 2>"$receipt/compile.stderr" || {
 rc=$?; cat "$receipt/compile.stderr" >&2; exit "$rc";
}
check_file() { [[ -f $1 && ! -L $1 && -s $1 && $(stat -c %h "$1") == 1 ]]; }
check_file "$stage/scalar040.object"
phase=link
step "$compiler" "$stage" scalar040 link --unproved "${links[@]}" "$stage/scalar040.object" >"$receipt/link.stdout" 2>"$receipt/link.stderr"
check_file "$stage/scalar040.link"
readelf -h "$stage/scalar040.link" >"$receipt/elf-header.txt"
grep -Eq 'Machine:.*X86-64' "$receipt/elf-header.txt"
readelf -l "$stage/scalar040.link" >"$receipt/elf-program-headers.txt"
! grep -w INTERP "$receipt/elf-program-headers.txt"
install -m 0555 "$stage/scalar040.link" "$receipt/scalar040.elf"
runroot=$(mktemp -d /tmp/public-scalar040-run.XXXXXXXX)
# bwrap resolves the owned input after dropping to UID 65534. Allow traversal only.
chmod 0711 "$runroot"
install -m 0555 "$stage/scalar040.link" "$runroot/scalar040.elf"
cmp -- "$receipt/scalar040.elf" "$runroot/scalar040.elf"
sha256sum "$compiler" "$stage/scalar040.object" "$receipt/scalar040.elf" | tee "$receipt/native-products.sha256"
phase=execute
rc=0
(ulimit -f 2048; timeout --kill-after=5s 180s sudo -n bwrap --unshare-all --unshare-user \
  --uid 65534 --gid 65534 --cap-drop ALL --die-with-parent --clearenv --setenv LC_ALL C --setenv HOME /tmp \
  --tmpfs /tmp --dev /dev --ro-bind "$runroot/scalar040.elf" /app --chdir /tmp /app </dev/null) \
  >"$receipt/observed.txt" 2>"$receipt/observed.stderr" || rc=$?
printf 'exit=%s stdout_lines=%s stderr_bytes=%s\n' "$rc" "$(wc -l <"$receipt/observed.txt")" "$(wc -c <"$receipt/observed.stderr")" | tee "$receipt/execution.txt"
[[ $rc == 0 && ! -s $receipt/observed.stderr ]]
phase=exact-comparison
cmp -- "$receipt/expected.txt" "$receipt/observed.txt"
node "$receipt/comparator.cjs" "$receipt/observed.txt"
sha256sum "$receipt/observed.txt" | tee "$receipt/observed.sha256"
echo 'Original stdlib milestone 040 matched all 65,585 lines byte-for-byte using the accepted Stage 5 compiler.'
phase=optional-mir
mir_status=0
timeout --kill-after=20s 40m bash -c 'set -Eeuo pipefail; source bootstrap/steps.sh; step "$@"' \
 _ "$compiler" "$stage" scalar040 mir "${opts[@]}" "$source_file" >"$receipt/mir.stdout" 2>"$receipt/mir.stderr" || mir_status=$?
if [[ $mir_status == 0 ]] && check_file "$stage/scalar040.mir"; then
 install -m 0444 "$stage/scalar040.mir" "$receipt/scalar040.mir"
 sha256sum "$receipt/scalar040.mir" >"$receipt/mir.sha256"
else
 printf 'No MIR acceptance; status=%s\n' "$mir_status" | tee "$receipt/mir-not-accepted.txt"
fi
phase=complete
