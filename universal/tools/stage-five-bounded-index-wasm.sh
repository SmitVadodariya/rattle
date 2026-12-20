#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $(uname -sm) == 'Linux x86_64' ]]
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-bounded-index-wasm
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "K2 WASM phase=%s status=%d\n" "$phase" "$rc"' EXIT
python3 - "$RUNNER_TEMP/k2-verified.zip" "$receipt" <<'PY'
import hashlib,re,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
with p.open("rb") as f:
    assert p.stat().st_size==303065 and hashlib.file_digest(f,"sha256").hexdigest()=="cc57c49557359b35f471cc3b6d10b21715f45b91ab0b2e87aada41f00b904150"
with zipfile.ZipFile(p) as z:
    names=z.namelist()
    assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    assert z.read("interpreter-result.txt")==b"returned 0\n" and z.read("interpret.stderr")==z.read("native.stderr")==b""
    records=dict((Path(l.split("  ",1)[1]).name,l.split("  ",1)[0]) for l in z.read("products.sha256").decode("ascii").splitlines())
    for name in ("index-fixture.mir","index.mir.txt","native-x64.txt","interpret.stdout"):
        info=z.getinfo(name);assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<1<<20
        data=z.read(name);assert sha(data)==records[name]
        with (o/name).open("xb") as w:w.write(data)
    out=z.read("native-x64.txt")
    assert out==z.read("interpret.stdout")==z.read("expected.txt") and len(out)==46132
    assert sha(out)=="d146cb5cf8fcdc9b672ce9dc8385f039436d5fcf82d85581be363afc29df1e52"
PY
python3 "$repo/universal/tools/stage-five-bounded-index-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/native-x64.txt" "$receipt/expected.txt"
cmp "$receipt/interpret.stdout" "$receipt/expected.txt"
phase=verify-geometry
python3 - "$RUNNER_TEMP/k1-geometry.zip" "$receipt" <<'PY'
import hashlib,sys,zipfile
from pathlib import Path
p,d=map(Path,sys.argv[1:])
assert p.stat().st_size==46425 and hashlib.sha256(p.read_bytes()).hexdigest()=="d71a7b719b3de9cd9afca5234ee6c7889179fd192834d88dd82603a6cde2b0e7"
with zipfile.ZipFile(p) as z:
    assert z.read("terminal.tsv")==b"complete\t0\n"
    for n,h in {"original040-x64-layout.tsv":"45eae0699f09958c82528aa9d088e83f219d8804757e8e0c1206b8ffae3d3203",
          "verified-layout-context.json":"ac9404696b55ad1267f71cb00f3f64649e7ed1918e24d803f3e29fde109ac116"}.items():
        b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
        (d/n).write_bytes(b)
PY
phase=lower
emit="$repo/universal/tools/stage-five-bounded-index-lower.py"
geom="$receipt/original040-x64-layout.tsv"
profile="$receipt/verified-layout-context.json"
with_layout=( "$geom" "$profile" "$receipt/cache" )
PYTHONDONTWRITEBYTECODE=1
export PYTHONDONTWRITEBYTECODE
python3 "$emit" "$receipt/index.mir.txt" "${with_layout[@]}" "$receipt/index.wasm" "$receipt/index-evidence.json"
python3 "$emit" "$receipt/index.mir.txt" "${with_layout[@]}" "$receipt/collapsed.wasm" "$receipt/collapsed-evidence.json" --collapse-index
python3 - "$receipt" <<'PY'
from pathlib import Path
import json,sys
p=Path(sys.argv[1]);s=(p/"index.mir.txt").read_text()
mutations={
 "bad-bound":("Constant(Usize, 7)","Constant(Usize, 8)"),
 "wrong-index":("Element(Copy(13))","Element(Copy(1))"),
 "array-type":("Const(7), Array(0, 1)","Const(8), Array(0, 1)"),
 "pointer-escape":("0:Return(Copy(2))","0:Return(Copy(21))"),
 "wrong-guard":("Binary(Ge, Usize","Binary(Gt, Usize"),
 "load-before-init":("1:Assign(14, Load","0:Assign(14, Load"),
}
for name,(a,b) in mutations.items():
    assert s.count(a)==1,(name,a)
    (p/(name+".txt")).write_text(s.replace(a,b))
v=json.loads((p/"verified-layout-context.json").read_bytes())
v["witnesses"]["wasm32-private"]=v["witnesses"]["x86_64-linux"]
(p/"cross-target.json").write_text(json.dumps(v))
PY
for control in bad-bound wrong-index array-type pointer-escape wrong-guard load-before-init; do
  if python3 "$emit" "$receipt/$control.txt" "${with_layout[@]}" "$receipt/refused-$control.wasm" "$receipt/refused-$control.json" 2>"$receipt/$control.rejection"; then exit 2; fi
  [[ ! -e "$receipt/refused-$control.wasm" && ! -e "$receipt/refused-$control.json" ]]
  grep -Fq 'not the eligible concrete guarded array witness' "$receipt/$control.rejection"
done
if python3 "$emit" "$receipt/index.mir.txt" "$geom" "$receipt/cross-target.json" "$receipt/cache" "$receipt/refused-context.wasm" "$receipt/refused-context.json" 2>"$receipt/cross-target.rejection"; then exit 2; fi
[[ ! -e "$receipt/refused-context.wasm" && ! -e "$receipt/refused-context.json" ]]
grep -Fq 'wrong target for concrete projection' "$receipt/cross-target.rejection"
phase=wasm-execute
node "$repo/universal/tools/stage-five-bounded-index-wasm.cjs" "$receipt"
cmp "$receipt/observed.txt" "$receipt/native-x64.txt"
cmp "$receipt/observed.txt" "$receipt/interpret.stdout"
cmp "$receipt/observed.txt" "$receipt/expected.txt"
[[ $(wc -l <"$receipt/observed.txt") == 4265 ]]
cat "$receipt/wasm-shape.json"
sha256sum "$receipt/"{observed.txt,index-fixture.mir,index.mir.txt,verified-layout-context.json,index-evidence.json,index.wasm,collapsed.wasm,wasm-shape.json} | tee "$receipt/verified-sha256.txt"
echo 'K2 verified actual bounded dynamic projection and real non-admission; rejected six typed mutations and one wrong target geometry.'
phase=complete
