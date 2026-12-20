#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
repo=$(git rev-parse --show-toplevel)
up=3237c1496bb7566637d2bacf51c67d8c984d4e56
receipt=$RUNNER_TEMP/stage5-iterator-transition
install -d -m 0700 "$receipt"
phase=preflight
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "K3 iterator transition phase=%s status=%d\n" "$phase" "$rc"' EXIT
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
    extract(z,'scalar040.elf',p/'scalar040.elf',300000,'aadb48601259774912ece625d386ec83333297e7bd6e14be7363e53fdacfb09a')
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
install -m 0444 "$repo/universal/tools/stage-five-iterator-transition-reader.rt" build/seam/main.rt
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
phase=sealed-core-input
python3 - "$RUNNER_TEMP/n2-core.zip" build/capsule/core.mir <<'PY'
import sys,zipfile,hashlib
from pathlib import Path
p,d=map(Path,sys.argv[1:])
with p.open("rb") as f:
    assert p.stat().st_size==1078648 and hashlib.file_digest(f,"sha256").hexdigest()=="7a53597e7e3e37a01e77aa148d85e665efb194285d8b70a0260b275e846d9e93"
with zipfile.ZipFile(p) as z:
    m=z.getinfo("core.mir")
    assert m.file_size==3246742
    b=z.read(m)
    assert hashlib.sha256(b).hexdigest()=="9aa8bf9edc0085b64f2694d035e21902879081628621d0736dbd087ccd80121f"
    with d.open("xb") as out:out.write(b)
PY
phase=library-MIR
install -d -m 0755 build/library-mir
install -m 0444 build/capsule/core.mir "$stage/core.mir"
library_names=(core os access global alloc heap std)
for n in "${library_names[@]}"; do
 for ext in interface codegen-interface; do
   install -m 0444 "$bodies/$n.$ext" "$stage/$n.$ext"
 done
done
for n in os access global alloc heap std; do
  /usr/bin/time -f 'elapsed=%e peak_rss_kib=%M exit=%x' -o "$receipt/$n.time" \
   timeout --kill-after=20s 45m bash -c 'set -Eeuo pipefail; source bootstrap/steps.sh; source_step "$@"' \
   _ "$compiler" "$stage" "library/$n" mir >"$receipt/$n.stdout" 2>"$receipt/$n.stderr" || {
     rc=$?; cat "$receipt/$n.stderr" >&2; exit "$rc";
   }
  check_file "$stage/$n.mir"
done
phase=fixture-build
install -m 0444 "$repo/universal/tools/stage-five-iterator-transition-fixture.rt" build/capsule/transition.rt
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
step "$compiler" "$stage" transitionfixture mir "${native_args[@]}" build/capsule/transition.rt
step "$compiler" "$stage" transitionfixture object --baseline "${native_args[@]}" build/capsule/transition.rt
native_objects=(); mir_args=(); libs=()
for n in core os access global alloc heap std; do
  native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir")
  install -m 0444 "$bodies/$n.bodies" "build/capsule/$n.bodies"
  libs+=("build/capsule/$n.bodies")
done
step "$compiler" "$stage" transitionfixture link --unproved "${native_objects[@]}" "$stage/transitionfixture.object"
check_file "$stage/transitionfixture.mir";check_file "$stage/transitionfixture.link"
install -m 0444 "$stage/transitionfixture.mir" "$receipt/transition-fixture.mir"
install -m 0444 build/capsule/transition.rt "$receipt/transition-fixture.rt"
install -m 0555 "$stage/transitionfixture.link" "$stage/transition-baseline"
install -m 0444 "$stage/transitionfixture.object" "$receipt/transition-baseline.object"
readelf -sW "$stage/transition-baseline" >"$receipt/baseline.symbols.txt"
objdump -drw -Mintel "$stage/transition-baseline" >"$receipt/baseline.disasm.txt"
$RUN_UNDER "$stage/wasmreader" entry "$stage/transitionfixture.mir" 'transitionfixture::transition' >"$receipt/transition.mir.txt"
cat "$receipt/transition.mir.txt"
grep -Fx 'DIRECT:3101176498261701519' "$receipt/transition.mir.txt"
grep -F 'Const(7)' "$receipt/transition.mir.txt"
phase=real-native-specialization
step "$compiler" "$stage" transitionfixture bodies "${native_args[@]}" build/capsule/transition.rt \
 >"$receipt/bodies.stdout" 2>"$receipt/bodies.stderr" || { cat "$receipt/bodies.stderr" >&2; exit 2; }
step "$compiler" "$stage" transitionfixture object --notes "$stage/transitionfixture.bodies" "${libs[@]}" \
 >"$receipt/optimized.stdout" 2>"$receipt/optimized.stderr" || { cat "$receipt/optimized.stderr" >&2; exit 2; }
check_file "$stage/transitionfixture.object"
install -m 0444 "$stage/transitionfixture.object" "$receipt/transition-dev.object"
step "$compiler" "$stage" transitionfixture link --unproved "${native_objects[@]}" "$stage/transitionfixture.object"
check_file "$stage/transitionfixture.link"
install -m 0555 "$stage/transitionfixture.link" "$stage/transition-dev"
readelf -sW "$stage/transition-dev" >"$receipt/dev.symbols.txt"
objdump -drw -Mintel "$stage/transition-dev" >"$receipt/dev.disasm.txt"
python3 "$repo/universal/tools/stage-five-iterator-transition-census.py" "$receipt" | tee "$receipt/emission-boundary.json"
phase=exact-reference
(ulimit -f 2048; $RUN_UNDER "$stage/transition-baseline") >"$receipt/native-baseline.txt" 2>"$receipt/native-baseline.stderr"
(ulimit -f 2048; $RUN_UNDER "$stage/transition-dev") >"$receipt/native-dev.txt" 2>"$receipt/native-dev.stderr"
[[ ! -s "$receipt/native-baseline.stderr" && ! -s "$receipt/native-dev.stderr" ]]
python3 "$repo/universal/tools/stage-five-iterator-transition-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/expected.txt" "$receipt/native-baseline.txt"
cmp "$receipt/expected.txt" "$receipt/native-dev.txt"
[[ $(wc -l <"$receipt/expected.txt") == 1536 ]]
phase=interpreter-reference
(ulimit -f 2048; timeout --kill-after=10s 90s $RUN_UNDER "$compiler" interpret --crate-name transitionfixture --output "$stage/transition-result.txt" "${mir_args[@]}" "$stage/transitionfixture.mir") \
 >"$receipt/interpret.stdout" 2>"$receipt/interpret.stderr"
cp -- "$stage/transition-result.txt" "$receipt/interpreter-result.txt"
grep -Fx 'returned 0' "$receipt/interpreter-result.txt"
[[ ! -s "$receipt/interpret.stderr" ]]
cmp "$receipt/expected.txt" "$receipt/interpret.stdout"
sha256sum "$receipt/"{transition-fixture.mir,transition-fixture.rt,transition.mir.txt,emission-boundary.json,baseline.disasm.txt,dev.disasm.txt,native-baseline.txt,native-dev.txt,interpret.stdout,expected.txt} | tee "$receipt/products.sha256"
echo 'K3 original core next transition matched baseline and specialized x64, interpreter, and oracle; no iterator target layout is admitted.'
phase=complete
