#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $(uname -sm) == 'Linux x86_64' ]]
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-loop-wasm
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "F1 WASM phase=%s status=%d\n" "$phase" "$rc"' EXIT
python3 - "$RUNNER_TEMP/f1-verified.zip" "$receipt" <<'PY'
import hashlib,re,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
with p.open("rb") as f:
    assert p.stat().st_size==67976 and hashlib.file_digest(f,"sha256").hexdigest()=="64cbdf983d9bc63d432dc68be30719f76f5e204d734ce52c2f935e9b06ca1a35"
with zipfile.ZipFile(p) as z:
    names=z.namelist()
    assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    assert z.read("interpreter-result.txt")==b"returned 0\n" and z.read("interpret.stderr")==z.read("native.stderr")==b""
    records=dict((Path(l.split("  ",1)[1]).name,l.split("  ",1)[0]) for l in z.read("products.sha256").decode("ascii").splitlines())
    for name in ("loop-fixture.mir","loop.mir.txt","native-x64.txt","interpret.stdout"):
        info=z.getinfo(name);assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<1<<20
        data=z.read(name);assert sha(data)==records[name]
        with (o/name).open("xb") as w:w.write(data)
    out=z.read("native-x64.txt")
    assert out==z.read("interpret.stdout")==z.read("expected.txt") and len(out)==44007
    assert sha(out)=="a0bc4412d828aff7c9e1c6ba5feaf4b298f58011554663715f85544e054a9330"
PY
python3 "$repo/universal/tools/stage-five-loop-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/native-x64.txt" "$receipt/expected.txt"
cmp "$receipt/interpret.stdout" "$receipt/expected.txt"
phase=lower
emit="$repo/universal/tools/stage-five-loop-lower.py"
python3 "$emit" "$receipt/loop.mir.txt" "$receipt/loop.wasm" "$receipt/loop-evidence.json"
cat "$receipt/loop-evidence.json"
python3 "$emit" "$receipt/loop.mir.txt" "$receipt/shorter.wasm" "$receipt/shorter-evidence.json" --shorter
python3 - "$receipt" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=(p/"loop.mir.txt").read_text()
mutations={
 "bound":(", Copy(4), Constant(Int(U32), 5))",", Copy(4), Constant(Int(U32), 4294967295))"),
 "step":("Add(Strict), Int(U32), Copy(4), Constant(Int(U32), 1)","Add(Strict), Int(U32), Copy(4), Constant(Int(U32), 0)"),
 "duplicate-case":("3:Arm([1])","3:Arm([0])"),
 "exit-depth":("3:Exit(1)","3:Exit(0)"),
 "live-static":("0:Return(Copy(3))","0:Return(Copy(2))"),
 "unsupported-load":("0:Return(Copy(3))","0:Assign(3, Load(Place { pointer: Copy(2), ty: Int(U32), projections: [] }))\n0:Return(Copy(3))"),
}
for name,(a,b) in mutations.items():
    assert s.count(a)==1,(name,a)
    (p/(name+".txt")).write_text(s.replace(a,b))
PY
for control in bound step duplicate-case exit-depth live-static unsupported-load; do
  if python3 "$emit" "$receipt/$control.txt" "$receipt/refused-$control.wasm" "$receipt/refused-$control.json" 2>"$receipt/$control.rejection"; then exit 2; fi
  [[ ! -e "$receipt/refused-$control.wasm" && ! -e "$receipt/refused-$control.json" ]]
  grep -Fq 'not the eligible typed bounded loop/switch' "$receipt/$control.rejection"
done
phase=wasm-execute
node "$repo/universal/tools/stage-five-loop-wasm.cjs" "$receipt"
cmp "$receipt/observed.txt" "$receipt/native-x64.txt"
cmp "$receipt/observed.txt" "$receipt/interpret.stdout"
cmp "$receipt/observed.txt" "$receipt/expected.txt"
[[ $(wc -l <"$receipt/observed.txt") == 4265 ]]
cat "$receipt/wasm-shape.json"
sha256sum "$receipt/"{observed.txt,loop-fixture.mir,loop.mir.txt,loop-evidence.json,loop.wasm,shorter.wasm,wasm-shape.json} | tee "$receipt/verified-sha256.txt"
echo 'F1 bounded loop/switch WASM: all 4,265 match native, official interpreter and independent oracle; six unsupported controls rejected; sensitivity differed on every case.'
phase=complete
