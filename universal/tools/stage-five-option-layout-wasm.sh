#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $(uname -sm) == 'Linux x86_64' ]]
repo=$(git rev-parse --show-toplevel)
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
receipt=$RUNNER_TEMP/stage5-option-wasm
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "J1 WASM phase=%s status=%d\n" "$phase" "$rc"' EXIT
python3 - "$RUNNER_TEMP/j1-verified.zip" "$receipt" <<'PY'
import hashlib,re,stat,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
with p.open("rb") as f:
    assert p.stat().st_size==71721 and hashlib.file_digest(f,"sha256").hexdigest()=="5c58e378e5f5d5cafcb0a6993692cd94fe96d79a1e2b389cde815e58b64d79c8"
with zipfile.ZipFile(p) as z:
    names=z.namelist()
    assert len(names)==len(set(names)) and z.read("terminal.tsv")==b"complete\t0\n"
    assert z.read("interpreter-result.txt")==b"returned 0\n" and z.read("interpret.stderr")==z.read("native.stderr")==b""
    records=dict((Path(l.split("  ",1)[1]).name,l.split("  ",1)[0]) for l in z.read("products.sha256").decode("ascii").splitlines())
    for name in ("option-fixture.mir","option.mir.txt","original040-x64-layout.tsv","native-x64.txt","interpret.stdout"):
        info=z.getinfo(name);assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<1<<20
        data=z.read(name);assert sha(data)==records[name]
        with (o/name).open("xb") as w:w.write(data)
    out=z.read("native-x64.txt")
    assert out==z.read("interpret.stdout")==z.read("expected.txt") and len(out)==45832
    assert sha(out)=="49c3ae700eee98566c2987b0f96ab60074fb43e20ffa114f22a39a60ce6135ed"
PY
python3 "$repo/universal/tools/stage-five-option-layout-oracle.py" >"$receipt/expected.txt"
cmp "$receipt/native-x64.txt" "$receipt/expected.txt"
cmp "$receipt/interpret.stdout" "$receipt/expected.txt"
phase=lower
emit="$repo/universal/tools/stage-five-option-layout-lower.py"
geom="$receipt/original040-x64-layout.tsv"
python3 "$emit" "$receipt/option.mir.txt" "$geom" "$receipt/option.wasm" "$receipt/option-evidence.json"
python3 "$emit" "$receipt/option.mir.txt" "$geom" "$receipt/invalid-tags.wasm" "$receipt/invalid-evidence.json" --invalid-tags
cat "$receipt/option-evidence.json"
python3 - "$receipt" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=(p/"option.mir.txt").read_text()
mutations={
 "offset":("Field(1, 0)","Field(1, 1)"),
 "none-payload":("Field(1, 0)","Field(0, 0)"),
 "different-type":("17723169604853152851","17723169604853152850"),
 "wrong-root":("pointer: Copy(4), ty: Term(1), projections: []","pointer: Copy(3), ty: Term(1), projections: []"),
 "escape-pointer":("0:Return(Copy(2))","0:Return(Copy(4))"),
 "invalid-variant":("1:Arm([1])","1:Arm([2])"),
}
for name,(a,b) in mutations.items():
    assert s.count(a)==1,(name,a)
    (p/(name+".txt")).write_text(s.replace(a,b))
g=(p/"original040-x64-layout.tsv").read_text()
assert g.count("tag_offset=0\ttag_size=4")==1
(p/"wrong-layout.tsv").write_text(g.replace("tag_offset=0\ttag_size=4","tag_offset=0\ttag_size=1"))
PY
for control in offset none-payload different-type wrong-root escape-pointer invalid-variant; do
  if python3 "$emit" "$receipt/$control.txt" "$geom" "$receipt/refused-$control.wasm" "$receipt/refused-$control.json" 2>"$receipt/$control.rejection"; then exit 2; fi
  [[ ! -e "$receipt/refused-$control.wasm" && ! -e "$receipt/refused-$control.json" ]]
  grep -Fq 'not the eligible rooted Core Option witness' "$receipt/$control.rejection"
done
if python3 "$emit" "$receipt/option.mir.txt" "$receipt/wrong-layout.tsv" "$receipt/refused-layout.wasm" "$receipt/refused-layout.json" 2>"$receipt/wrong-layout.rejection"; then exit 3; fi
[[ ! -e "$receipt/refused-layout.wasm" && ! -e "$receipt/refused-layout.json" ]]
grep -Fq 'inconsistent original 040 x64 Option geometry' "$receipt/wrong-layout.rejection"
phase=wasm-execute
node "$repo/universal/tools/stage-five-option-layout-wasm.cjs" "$receipt"
cmp "$receipt/observed.txt" "$receipt/native-x64.txt"
cmp "$receipt/observed.txt" "$receipt/interpret.stdout"
cmp "$receipt/observed.txt" "$receipt/expected.txt"
[[ $(wc -l <"$receipt/observed.txt") == 4265 ]]
cat "$receipt/wasm-shape.json"
sha256sum "$receipt/"{observed.txt,option-fixture.mir,option.mir.txt,original040-x64-layout.tsv,option-evidence.json,option.wasm,invalid-tags.wasm,wasm-shape.json} | tee "$receipt/verified-sha256.txt"
echo 'J1 rooted Core Option WASM: exact 4,265 comparisons, six unsupported witnesses and a wrong layout refused; both deliberately invalid full-width tags trapped before payload.'
phase=complete
