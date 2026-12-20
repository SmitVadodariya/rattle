#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $(uname -sm) == 'Linux x86_64' ]]
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-compose-wasm
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "P1 WASM phase=%s status=%d\n" "$phase" "$rc"' EXIT
python3 - "$RUNNER_TEMP/p1-verified.zip" "$receipt" <<'PY'
import hashlib,re,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
with p.open("rb") as f:
    assert p.stat().st_size==71553 and hashlib.file_digest(f,"sha256").hexdigest()=="ecba5ca4e7c8b610bd5bed8828f72ee52ec5d2adc766a7480eff6dcdfd72e6a8"
with zipfile.ZipFile(p) as z:
    names=z.namelist()
    assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    assert z.read("interpreter-result.txt")==b"returned 0\n" and z.read("interpret.stderr")==z.read("native.stderr")==b""
    records=dict((Path(l.split("  ",1)[1]).name,l.split("  ",1)[0]) for l in z.read("products.sha256").decode("ascii").splitlines())
    for name in ("compose-fixture.mir","compose.mir.txt","native-x64.txt","interpret.stdout"):
        info=z.getinfo(name);assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<1<<20
        data=z.read(name);assert sha(data)==records[name]
        with (o/name).open("xb") as w:w.write(data)
    out=z.read("native-x64.txt")
    assert out==z.read("interpret.stdout")==z.read("expected.txt") and len(out)==45223
    assert sha(out)=="688472f4542d333c577d5221aa5d0ff272ad24a28cb4e1c8384646fe81072985"
PY
python3 "$repo/universal/tools/stage-five-compose-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/native-x64.txt" "$receipt/expected.txt"
cmp "$receipt/interpret.stdout" "$receipt/expected.txt"
phase=lower
emit="$repo/universal/tools/stage-five-compose-lower.py"
python3 "$emit" "$receipt/compose.mir.txt" "$receipt/compose.wasm" "$receipt/compose-evidence.json"
cat "$receipt/compose-evidence.json"
python3 "$emit" "$receipt/compose.mir.txt" "$receipt/shorter.wasm" "$receipt/shorter-evidence.json" --shorter
python3 "$emit" "$receipt/compose.mir.txt" "$receipt/moved.wasm" "$receipt/moved-evidence.json" --moved
python3 - "$receipt" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=(p/"compose.mir.txt").read_text()
mutations={
 "bound":(", Copy(6), Constant(Int(U32), 5))",", Copy(6), Constant(Int(U32), 4294967295))"),
 "zero-step":("Add(Strict), Int(U32), Copy(6), Constant(Int(U32), 1)","Add(Strict), Int(U32), Copy(6), Constant(Int(U32), 0)"),
 "duplicate-case":("4:Arm([1])","4:Arm([0])"),
 "exit-depth":("4:Exit(1)","4:Exit(0)"),
 "pointer-escape":("0:Return(Copy(3))","0:Return(Copy(5))"),
 "wrong-field":("Extract(Copy(16), 0, 1)","Extract(Copy(16), 0, 2)"),
}
for name,(a,b) in mutations.items():
    assert s.count(a)==1,(name,a)
    (p/(name+".txt")).write_text(s.replace(a,b))
PY
for control in bound zero-step duplicate-case exit-depth pointer-escape wrong-field; do
  if python3 "$emit" "$receipt/$control.txt" "$receipt/refused-$control.wasm" "$receipt/refused-$control.json" 2>"$receipt/$control.rejection"; then exit 2; fi
  [[ ! -e "$receipt/refused-$control.wasm" && ! -e "$receipt/refused-$control.json" ]]
  grep -Fq 'not the eligible composed typed witness' "$receipt/$control.rejection"
done
phase=wasm-execute
node "$repo/universal/tools/stage-five-compose-wasm.cjs" "$receipt"
cmp "$receipt/observed.txt" "$receipt/native-x64.txt"
cmp "$receipt/observed.txt" "$receipt/interpret.stdout"
cmp "$receipt/observed.txt" "$receipt/expected.txt"
[[ $(wc -l <"$receipt/observed.txt") == 4265 ]]
cat "$receipt/wasm-shape.json"
sha256sum "$receipt/"{observed.txt,compose-fixture.mir,compose.mir.txt,compose-evidence.json,compose.wasm,shorter.wasm,moved.wasm,wasm-shape.json} | tee "$receipt/verified-sha256.txt"
echo 'P1 composed storage/control WASM: all 4,265 match native, official interpreter and independent oracle; six unsupported controls rejected; independent loop/storage sensitivity controls both detected.'
phase=complete
