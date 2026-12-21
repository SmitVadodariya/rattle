
"""Strict same-emission receipt verifier. This never enables target borrowing."""
from pathlib import Path
import json
import sys
import zipfile

def verify(read):
    def rows(name):
        return [json.loads(row) for row in read(name).decode("utf-8").splitlines()]
    def one(seq,kind):
        matching=[(i,item) for i,item in enumerate(seq) if item["kind"]==kind]
        assert len(matching)==1,(kind,matching)
        return matching[0]
    def only_unapproved(seq):
        assert not any(row.get("target_borrow_authorized") not in (None, False) for row in seq)
    original=rows("original.jsonl")
    p,solved=one(original,"same-admission")
    q,emit=one(original,"emitted-at-point")
    r,packed=one(original,"packed-call")
    assert p < q < r
    assert solved["caller"]=="1549270813374433682"
    assert solved["same_compiler_body"] is True and solved["official_solution"] is True
    assert (solved["point"],solved["loan_point"],solved["loan"],solved["root"],solved["argument"])==(5,4,0,1,3)
    for key in ("point","argument","destination"):
        assert solved[key]==emit[key],key
    assert packed["argument"]==emit["packed_argument"]==3
    assert packed["destination"]==emit["packed_destination"]==4
    assert packed["callee"]==emit["callee"]=="15483147634422997013"
    assert emit["local_ordinal"]==2
    assert packed["path"]=="root/0/2"
    assert all(row["exact_bytes"] is True for row in original if row["kind"]=="checked-packed-binding")
    assert [row["role"] for row in original if row["kind"]=="checked-packed-binding"]==["caller","callee"]
    assert not any(row["kind"] in {"same-admission-refused","emitter-refused"} for row in original)
    duplicate=rows("duplicate-authentic-trace.txt")
    assert any(row["kind"]=="same-admission-refused" for row in duplicate)
    assert not any(row["kind"]=="same-admission" for row in duplicate)
    assert len([row for row in duplicate if row["kind"]=="emitted-at-point"])==2
    assert [row["role"] for row in duplicate if row["kind"]=="checked-packed-binding"]==["caller","callee"]
    assert read("duplicate-authentic.rejection").strip()==b"not one closed packed direct call"
    conflict=rows("conflict.jsonl")
    assert conflict==[{"kind":"refusal","diagnostic":"overlap-with-live-shared-loan"}]
    mismatch_names=("mismatch-caller","mismatch-callee")
    for case in mismatch_names:
        assert read(case+".rejection").strip()==b"official checked/packed bytes differ"
        assert not any(row["kind"]=="native-evidence-only" for row in rows(case+".jsonl.part"))
    assert read("wrong-target.rejection").strip()==b"no official layout authority for requested target"
    wrong=rows("wrong-target.jsonl.part")
    assert one(wrong,"official-layout")[1]["authority"]=="rattle-x86_64-linux"
    assert not any(row["kind"]=="native-evidence-only" for row in wrong)
    assert read("native.status").strip()==b"27"
    assert read("interpreter.status").strip()==b"returned 27"
    assert all(read(case+ext)==b"" for case in ("native","interpreter") for ext in (".stdout",".stderr"))
    for sample in (original,duplicate,conflict,wrong,*(rows(case+".jsonl.part") for case in mismatch_names)):
        only_unapproved(sample)
    return {"stage":"K30","same_admission":solved,"emitter":emit,"packed":packed,
            "controls":{"authentic_duplicate":2,"shared_overlap_rejected":True,"packed_mismatches":2,
                        "native_geometry_mislabelling_rejected":True},
            "native_exit":27,"interpreter_return":27,"target_borrow_authorized":False}

p=Path(sys.argv[1])
if p.is_dir():
    result=verify(lambda name:(p/name).read_bytes())
else:
    with zipfile.ZipFile(p) as z:
        assert len(z.namelist())==len(set(z.namelist()))
        result=verify(z.read)
print(json.dumps(result,indent=2))
