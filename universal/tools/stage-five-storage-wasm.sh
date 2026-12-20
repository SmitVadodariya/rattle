#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $(uname -sm) == 'Linux x86_64' ]]
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-storage-wasm
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "M1 WASM phase=%s status=%d\n" "$phase" "$rc"' EXIT
python3 - "$RUNNER_TEMP/m1-verified.zip" "$receipt" <<'PY'
import hashlib,re,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
with p.open("rb") as f:
    assert p.stat().st_size==64846 and hashlib.file_digest(f,"sha256").hexdigest()=="b5e8a5254e4c1dacedcb723cab996772189fbada7ca071b6bbb3e002a6d6f6a9"
with zipfile.ZipFile(p) as z:
    names=z.namelist()
    assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    assert z.read("interpreter-result.txt")==b"returned 0\n" and z.read("interpret.stderr")==z.read("native.stderr")==b""
    records=dict((Path(l.split("  ",1)[1]).name,l.split("  ",1)[0]) for l in z.read("products.sha256").decode("ascii").splitlines())
    for name in ("storage-fixture.mir","storage.mir.txt","native-x64.txt","interpret.stdout"):
        info=z.getinfo(name);assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<1<<20
        data=z.read(name);assert sha(data)==records[name]
        with (o/name).open("xb") as w:w.write(data)
    out=z.read("native-x64.txt")
    assert out==z.read("interpret.stdout")==z.read("expected.txt") and len(out)==42250
    assert sha(out)=="474d9e6c142416dd4948493cbc5aee4a46d4fdfa98554b5f22315f0de5682ebf"
PY
python3 "$repo/universal/tools/stage-five-storage-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/native-x64.txt" "$receipt/expected.txt"
cmp "$receipt/interpret.stdout" "$receipt/expected.txt"
phase=lower
emit="$repo/universal/tools/stage-five-storage-lower.py"
python3 "$emit" "$receipt/storage.mir.txt" "$receipt/slots.wasm" "$receipt/memory-evidence.json"
cat "$receipt/memory-evidence.json"
python3 - "$receipt" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=(p/"storage.mir.txt").read_text()
q=s.splitlines()
init=next(i for i,l in enumerate(q) if "Store(Place" in l and "projections: []" in l)
load=next(i for i,l in enumerate(q) if "Load(Place" in l)
t=q.copy(); row=t.pop(init); t.insert(load,row)
(p/"before-init.txt").write_text("\n".join(t)+"\n")
assert "Field(0, 1)" in s and "Return(Copy(2))" in s and "AddressOf(Place { pointer: Copy(3)" in s
(p/"field-oob.txt").write_text(s.replace("Field(0, 1)","Field(0, 2)"))
(p/"escape-pointer.txt").write_text(s.replace("Return(Copy(2))","Return(Copy(4))"))
(p/"wrong-root.txt").write_text(s.replace("AddressOf(Place { pointer: Copy(3)","AddressOf(Place { pointer: Copy(1)"))
(p/"outside-lifetime.txt").write_text(s.replace("1:Assign(7, Load","0:Assign(7, Load"))
PY
for control in before-init field-oob escape-pointer wrong-root outside-lifetime; do
  if python3 "$emit" "$receipt/$control.txt" "$receipt/refused-$control.wasm" "$receipt/refused-$control.json" 2>"$receipt/$control.rejection"; then exit 2; fi
  [[ ! -e "$receipt/refused-$control.wasm" && ! -e "$receipt/refused-$control.json" ]]
done
phase=wasm-execute
node "$repo/universal/tools/stage-five-storage-wasm.cjs" "$receipt"
cmp "$receipt/observed.txt" "$receipt/native-x64.txt"
cmp "$receipt/observed.txt" "$receipt/interpret.stdout"
cmp "$receipt/observed.txt" "$receipt/expected.txt"
[[ $(wc -l <"$receipt/observed.txt") == 4265 ]]
sha256sum "$receipt/"{observed.txt,storage-fixture.mir,storage.mir.txt,memory-evidence.json,slots.wasm} | tee "$receipt/verified-sha256.txt"
echo 'M1 private memory WASM: all 4,265 actual observations match native/official interpreter/oracle; five invalid-use controls rejected.'
phase=complete
