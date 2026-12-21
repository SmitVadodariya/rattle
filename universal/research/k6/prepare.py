"""Prepare a read-only control-flow audit of Core + a real-input client.
Run from the pinned I1 checkout; generated files live in the runner temp dir.
"""
import csv, hashlib, pathlib, re, sys
from pathlib import Path
R=Path(sys.argv[1]); K=Path(sys.argv[2]); D=Path(sys.argv[3]); D.mkdir(exist_ok=True)
s=(R/"universal/tools/stage-five-iterator.sh").read_text()
reader=(R/"universal/tools/stage-five-iterator-reader.rt").read_text()
insert='''"core::array::iter::Window::impl-Drop::drop" |
      "core::mem::needs_drop" |
      "core::ops::Drop::drops_nothing" |
      "core::ops::impl-Drop-for-T::drops_nothing" |
      "core::ops::impl-Drop-for-T-N::drops_nothing" |
      "core::slot::impl-Drop-for-Slot-T::drops_nothing" |
      "core::ops::impl-Drop-for-T-N::drop" |
      "core::ops::impl-Drop-for-T::drop" |
      '''
anchor='"core::array::iter::impl-IntoIterator-for-T-N::into_iter" |'
assert reader.count(anchor)==1
(D/"reader.rt").write_text(reader.replace(anchor,insert+anchor))
# Preserve genuine I1 transport inventories, pinned graph and cage. Do not
# rebuild or edit the production compiler or mutate the archived I1 program.
pre,rest=s.split("phase=measure-original-and-core\n")
old='$(git rev-parse HEAD) == "$GITHUB_SHA"';assert pre.count(old)==1
pre=pre.replace(old,'$(git rev-parse HEAD) == "9956ed0e130650c6f55972c27ff627444f58354b"')
old='"$repo/universal/tools/stage-five-iterator-reader.rt"';assert pre.count(old)==1
pre=pre.replace(old,'"$K6/reader.rt"').replace('receipt=$RUNNER_TEMP/stage5-040-iterator','receipt=$RUNNER_TEMP/k6-receipt')
body=rest.split('phase=fixture-build\n',1)[1].split('$RUN_UNDER "$stage/wasmreader" entry "$stage/iterfixture.mir"',1)[0]
old='"$repo/universal/tools/stage-five-iterator-fixture.rt"';assert body.count(old)==1
body=body.replace(old,'"$K6/client.rt"')
tail=r'''
phase=real-drop-inventory
$RUN_UNDER "$stage/wasmreader" family "$stage/core.mir" > "$receipt/core-family.mir.txt"
$RUN_UNDER "$stage/wasmreader" index "$stage/core.mir" > "$receipt/core.symbols.tsv"
phase=hardware-data-client
'''
tail+=body+r'''
phase=run-native-and-interpreter
(ulimit -f 2048; $RUN_UNDER "$stage/iterfixture") >"$receipt/native-x64.txt" 2>"$receipt/native.stderr"
test ! -s "$receipt/native.stderr"; cmp "$K6/expected.txt" "$receipt/native-x64.txt"
(ulimit -f 2048; timeout --kill-after=10s 240s $RUN_UNDER "$compiler" interpret --crate-name iterfixture --output "$stage/iterator-interpret-result.txt" "${mir_args[@]}" "$stage/iterfixture.mir") > "$receipt/interpret.stdout" 2>"$receipt/interpret.stderr"
grep -Fx 'returned 0' "$stage/iterator-interpret-result.txt"
test ! -s "$receipt/interpret.stderr"; cmp "$receipt/native-x64.txt" "$receipt/interpret.stdout"
cp "$K6/expected.txt" "$receipt/"
sha256sum "$stage/core.mir" "$receipt"/{core-family.mir.txt,iterator-fixture.mir,iterator-fixture.rt,native-x64.txt,interpret.stdout,expected.txt} > "$receipt/products.sha256"
phase=complete
'''
(D/"run.sh").write_text(pre+tail)
samples=(K.parent/"k4/evidence/samples.csv").read_bytes()
assert hashlib.sha256(samples).hexdigest()=="c4bdab702fcea4b2d66be47547da5ab3c0a01c6d626f415f7972f43aee9e0b5d"
rows=list(csv.DictReader(samples.decode().splitlines()));assert len(rows)==256
v=[int(r["actual"]) for r in rows]
sets=[v[i:i+7] for i in range(0,250,7)]+[v[-7:]]
assert len(sets)==37 and set(x for a in sets for x in a)==set(v)
fixture="""#![dialect(Rust)]
fn check(a: [u32;7]) {
    for k in 0..8 {
        let mut it=a.into_iter();
        for _ in 0..k { assert!(it.next().is_some()); }
        println!("{}", it.as_slice().len());
        match it.next() {
            Some(v) => { println!("{}",1u32); println!("{}",v); }
            None => { println!("{}",0u32); println!("{}",0u32); }
        }
        println!("{}",it.as_slice().len());
        core::mem::drop(it);
    }
}
fn main() {
    println!("{}", if core::mem::needs_drop::<u32>() { 1u32 } else { 0u32 });
"""
outputs=[0]
for a in sets:
    fixture+="    check(["+",".join(str(x)+"u32" for x in a)+"]);\n"
    for k in range(8):
        outputs.extend([7-k,int(k!=7),a[k] if k!=7 else 0,max(0,6-k)])
(D/"client.rt").write_text(fixture+"}\n")
(D/"expected.txt").write_text("".join(f"{n}\n" for n in outputs))
