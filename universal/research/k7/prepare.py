"""Extend the published K6 read-only reader; inspect the exact K6 client binary
and real Core impl declarations. No post-specialization guesses or target emitter.
"""
import hashlib,pathlib,re,sys
from pathlib import Path
D=Path(sys.argv[1])
r=(D/"reader.rt").read_text()
a='"scalar040::main" | "iterfixture::take7"'; assert r.count(a)==1
r=r.replace(a,a+' | "iterfixture::check" | "iterfixture::main"')
a='"core::array::iter::IntoIter" | "core::array::iter::Window" |'
names='"core::ops::Drop" | "core::ops::impl-Drop-for-T" | "core::ops::impl-Drop-for-T-N" | "core::slot::impl-Drop-for-Slot-T" | "core::array::iter::Window::impl-Drop" | "core::option::Option::impl-Drop" | "core::array::iter::impl-Drop-for-IntoIter-T-N" | '
assert r.count(a)==1
r=r.replace(a,names+a)
(D/"reader.rt").write_text(r)
s=(D/"run.sh").read_text()
pre=s.split("phase=library-MIR\n")[0]
assert pre!=s
pre=pre.replace('receipt=$RUNNER_TEMP/k6-receipt','receipt=$RUNNER_TEMP/k7-receipt')
extra=r'''
phase=authenticate-original-client
python3 - "$RUNNER_TEMP/k6-pass.zip" build/capsule/k6-original.mir <<'PY'
from pathlib import Path
import hashlib,sys,zipfile
p,d=map(Path,sys.argv[1:]); assert hashlib.sha256(p.read_bytes()).hexdigest()=="0748b186fa526acde1c95ff30051cc0e6efe5fc69b36ac3b72d4b36438dd1905"
with zipfile.ZipFile(p) as z:b=z.read("iterator-fixture.mir")
assert hashlib.sha256(b).hexdigest()=="3a6bea749111e3641acba4460087ddb593ca9211b6ebe4de779d65e67b6d7319"
d.write_bytes(b)
PY
phase=resolve-original-witness-evidence
$RUN_UNDER "$stage/wasmreader" family build/capsule/core.mir > "$receipt/core.mir.txt"
$RUN_UNDER "$stage/wasmreader" index build/capsule/core.mir > "$receipt/symbols.tsv"
$RUN_UNDER "$stage/wasmreader" entry build/capsule/k6-original.mir 'iterfixture::check' > "$receipt/check.mir.txt"
$RUN_UNDER "$stage/wasmreader" entry build/capsule/k6-original.mir 'iterfixture::main' > "$receipt/main.mir.txt"
grep -E '^definition=core::(ops::Drop|ops::impl-Drop-for-T|slot::impl-Drop-for-Slot-T)' "$receipt/core.mir.txt" | head -c 8000
sha256sum "$receipt"/{main.mir.txt,core.mir.txt,check.mir.txt} build/capsule/{core.mir,k6-original.mir} > "$receipt/products.sha256"
phase=complete
'''
(D/"run.sh").write_text(pre+extra)
