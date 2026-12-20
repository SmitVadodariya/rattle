#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
repo=$(git rev-parse --show-toplevel)
up=3237c1496bb7566637d2bacf51c67d8c984d4e56
receipt=$RUNNER_TEMP/stage5-ops-mir
install -d -m 0700 "$receipt"
phase=preflight
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "wasm seam phase=%s status=%d\n" "$phase" "$rc"' EXIT
[[ $(uname -sm) == 'Linux x86_64' && $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
grep -qw avx2 /proc/cpuinfo
git diff --no-ext-diff --exit-code "$up" -- antt rattle x86-model
top=$(mktemp -d /tmp/rattle-public-stage3.XXXXXXXX)
chmod 0755 "$top"
git archive --format=tar "$up" rattle | tar -x --no-same-owner -C "$top"
[[ ! -e $top/.git && ! -e $top/rattle/.git ]]
cd "$top/rattle"
install -d -m 0755 build/{capsule,validated-input,seam}
install -d -m 0777 build/stage3
source bootstrap/steps.sh
transport=$repo/universal/tools/stage-three-transport.py
python3 "$repo/universal/tools/stage-five-scalar040-inputs.py" binary "$RUNNER_TEMP/stage5-accepted.zip" build/validated-input
want=9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da
phase=verified-transport
python3 - "$RUNNER_TEMP" build/capsule "$receipt" "$repo/universal/tools/stage-five-wasm-shards.tsv" <<'PY'
import sys,hashlib,zipfile
from pathlib import Path
r,p,o,table=map(Path,sys.argv[1:])
def sha(f):
    with f.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()
def exact_file(f,size,h):
    assert f.is_file() and not f.is_symlink() and f.stat().st_size==size and sha(f)==h
def extract(z,name,d,limit,digest=None):
    m=z.getinfo(name)
    assert not m.is_dir() and 0 < m.file_size <=limit
    b=z.read(m)
    assert len(b)==m.file_size and (digest is None or hashlib.sha256(b).hexdigest()==digest)
    with d.open('xb') as w:w.write(b)
exact_file(r/'native040.zip',726741,'5863d0601d2fee19056e1b2b02a660d8402a5202e5f332ae65abb4f2e8087861')
with zipfile.ZipFile(r/'native040.zip') as z:
    extract(z,'scalar040.mir',p/'scalar040.mir',8192,'d32f93e4d611909b1d3b660e58325ad63830408896f85f34b255e75f392eca33')
with zipfile.ZipFile(r/'stage5-accepted.zip') as z:
    extract(z,'antt-musl-image',p/'antt-musl-image',60000000,'9980da911864f150123f594c692a61f4950289f77c9c538c1fda1681ffd30e01')
rows=[s.split('\t') for s in table.read_text().splitlines()]
assert len(rows)==20
for i,(n,aid,b,h) in enumerate(rows,1):
    assert int(n)==i and int(aid)>0
    f=r/f'wasm-shard-{n}.zip';exact_file(f,int(b),h)
    with zipfile.ZipFile(f) as z:
        pin=f'opt-{n}.sha256';inner=f'opt-{n}.zip'
        names=z.namelist();assert len(names)==2 and set(names)=={pin,inner}
        extract(z,pin,r/pin,65)
        extract(z,inner,r/inner,24*1024*1024,(r/pin).read_text().strip())
print('Verified exact 040 native witness, image and twenty Stage 5 object transports.')
PY
core=$(mktemp -d "$RUNNER_TEMP/wasm-core.XXXXXXXX")
bodies=$(mktemp -d "$RUNNER_TEMP/wasm-bodies.XXXXXXXX")
objects=$(mktemp -d "$RUNNER_TEMP/wasm-objects.XXXXXXXX")
python3 "$repo/universal/tools/stage-five-core-input.py" core "$RUNNER_TEMP/stage5-core.zip" "$core"
mapfile -t list < <(crates compiler/cli/rattle)
[[ ${#list[@]} == 209 && $(printf '%s\n' "${list[@]}" | sha256sum | cut -d' ' -f1) == a1f3770a45eff1660c94515c87435c92daf84ee9232dee449a1c11f496b4edcc ]]
all=()
of=()
for pkg in "${list[@]}"; do n=$(name "$pkg"); all+=("$n.bodies" "$n.interface" "$n.codegen-interface"); of+=("$n.object"); done
STAGE5_BODY_RUN=50602251255 STAGE5_BODY_COMMIT=eb01726233d904b57a9addeb112c1d88dd016143 \
STAGE5_BODY_OUTER=93c5e684f1900a0dd3718b2448d26cbc4fa482d4cd3c13175dfb6ad224245332 \
STAGE5_BODY_INNER=f08e0e149559b2c6545ffdfe057d0f39c08f0131018def908632e81c709acb4d STAGE5_BODY_BYTES=40881100 \
 python3 "$repo/universal/tools/stage-five-previous.py" "$RUNNER_TEMP/stage5-bodies.zip" "$RUNNER_TEMP/wasm-checked-bodies.zip" "$bodies" "$transport" "${all[@]}"
for ((sid=1;sid<=20;sid++)); do
 lo=$((1+(sid-1)*208/20));hi=$((1+sid*208/20))
 part=$(mktemp -d "$RUNNER_TEMP/wasm-opt-part.XXXXXXXX")
 GITHUB_RUN_ID=50602554108 GITHUB_SHA=27e7a629afb59a87d4d81f37aef1a29c591b58d6 \
  python3 "$transport" restore "$part" "$RUNNER_TEMP/opt-$sid.zip" "opt-$sid" "$(cat "$RUNNER_TEMP/opt-$sid.sha256")" "${of[@]:lo:hi-lo}"
 for o in "${of[@]:lo:hi-lo}"; do [[ ! -e $objects/$o ]];install -m 0444 "$part/$o" "$objects/$o"; done
done
install -m 0444 "$core/core.object" "$objects/core.object"
export RUN_UNDER="bash $repo/universal/tools/stage-three-cage.sh"
compiler=build/validated-input/rattle-stage5
stage=build/stage3
install -m 0444 "$repo/universal/tools/stage-five-ops-reader.rt" build/seam/main.rt
readonly direct=(library/core library/std compiler/cli compiler/backend/codegen compiler/backend/bodies:mir_library compiler/mir compiler/limits)
options=()
for dep in "${direct[@]}"; do
 n=$(name "$dep")
 for kind in interface codegen-interface; do install -m 0444 "$bodies/$n.$kind" "build/capsule/$n.$kind"; done
 options+=(--interface "build/capsule/$n.interface" --codegen-interface "build/capsule/$n.codegen-interface")
done
# Link exactly the union of dependencies from the pinned build graph.
declare -A unique=()
links=()
for dep in "${direct[@]}"; do
 dependencies_list=$(crates "$dep")
 for pkg in $dependencies_list; do
  n=$(name "$pkg")
  if [[ ${unique[$n]:-} ]]; then continue; fi
  unique[$n]=1
  install -m 0444 "$objects/$n.object" "build/capsule/$n.object"
  links+=("build/capsule/$n.object")
 done
done
check_file() { [[ -f $1 && ! -L $1 && -s $1 && $(stat -c %h "$1") == 1 ]]; }
phase=reader-compile
step "$compiler" "$stage" wasmreader object --baseline "${options[@]}" build/seam/main.rt \
  >"$receipt/build.stdout" 2>"$receipt/build.stderr" || { rc=$?; cat "$receipt/build.stderr" >&2; exit "$rc"; }
check_file "$stage/wasmreader.object"
phase=reader-link
step "$compiler" "$stage" wasmreader link --unproved --image build/capsule/antt-musl-image "${links[@]}" "$stage/wasmreader.object" \
  >"$receipt/link.stdout" 2>"$receipt/link.stderr" || { rc=$?; cat "$receipt/link.stderr" >&2; exit "$rc"; }
check_file "$stage/wasmreader.link"
install -m 0555 "$stage/wasmreader.link" "$stage/wasmreader"
sha256sum "$stage/wasmreader" | tee "$receipt/reader.sha256"
phase=derive-core-mir
step "$compiler" "$stage" core mir library/core/src/lib.rt >"$receipt/core-compile.stdout" 2>"$receipt/core-compile.stderr" || {
 rc=$?;cat "$receipt/core-compile.stderr" >&2;exit "$rc";
}
check_file "$stage/core.mir"
install -m 0444 "$stage/core.mir" "$receipt/core.mir"
phase=derive-fixture-mir
install -m 0444 "$repo/universal/tools/stage-five-ops-fixture.rt" build/capsule/ops-fixture.rt
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
step "$compiler" "$stage" opsfixture mir "${native_args[@]}" build/capsule/ops-fixture.rt
step "$compiler" "$stage" opsfixture object --baseline "${native_args[@]}" build/capsule/ops-fixture.rt
readonly native_libs=(core os access global alloc heap std)
native_objects=()
for n in "${native_libs[@]}"; do native_objects+=("build/capsule/$n.object"); done
step "$compiler" "$stage" opsfixture link --unproved "${native_objects[@]}" "$stage/opsfixture.object"
check_file "$stage/opsfixture.mir"
check_file "$stage/opsfixture.link"
install -m 0444 "$stage/opsfixture.mir" "$receipt/fixture.mir"
install -m 0555 "$stage/opsfixture.link" "$stage/opsfixture"
install -m 0444 build/capsule/ops-fixture.rt "$receipt/fixture.rt"
(ulimit -f 2048; $RUN_UNDER "$stage/opsfixture") >"$receipt/native-x64.csv" 2>"$receipt/native.stderr"
[[ ! -s "$receipt/native.stderr" && $(wc -l <"$receipt/native-x64.csv") == 4265 ]]
phase=typed-decode
for op in add sub mul; do
 $RUN_UNDER "$stage/wasmreader" "$stage/core.mir" "wrapping_$op" >"$receipt/$op.tsv" 2>"$receipt/$op.provenance" || {
  rc=$?;cat "$receipt/$op.provenance" >&2;exit "$rc";
 }
 grep -q "^$op" "$receipt/$op.tsv"
 cat "$receipt/$op.provenance" "$receipt/$op.tsv"
done
for op in and copy constant mixed; do
 $RUN_UNDER "$stage/wasmreader" "$stage/opsfixture.mir" "opsfixture::${op}_u32" >"$receipt/$op.tsv" 2>"$receipt/$op.provenance" || {
  rc=$?;cat "$receipt/$op.provenance" >&2;exit "$rc";
 }
 cat "$receipt/$op.provenance" "$receipt/$op.tsv"
done
phase=reference
python3 "$repo/universal/tools/stage-five-ops-oracle.py" >"$receipt/independent.csv"
cmp "$receipt/independent.csv" "$receipt/native-x64.csv"
sha256sum "$stage/wasmreader" "$receipt/"{core.mir,fixture.mir,fixture.rt,add.tsv,sub.tsv,mul.tsv,and.tsv,copy.tsv,constant.tsv,mixed.tsv,native-x64.csv,independent.csv} | tee "$receipt/products.sha256"
echo 'Seven restrictions extracted actual Rattle-generated MIR; 29,855 results match independent Python reference.'
phase=complete
