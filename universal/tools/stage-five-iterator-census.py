#!/usr/bin/env python3
"""Check that the actual original and probe call precisely the same core identities."""
import collections, json, re, sys
from pathlib import Path
base=Path(sys.argv[1])
def data(name):return (base/name).read_text()
def call_records(text):
    return [int(x) for x in re.findall(r"^DIRECT:(\d+)$",text,re.M)]
def entry_sections(text):
    groups={}
    for s in re.split(r"(?m)^entry=",text)[1:]:
        name,_,_=s.partition("\t")
        if name in groups:raise ValueError("duplicate typed identity")
        groups[name]=s
    return groups
core=entry_sections(data("core-family.mir.txt"))
origin=data("original040.mir.txt")
probe=data("take7.mir.txt")
expected={"into_iter":13964988360723914664,"next":3101176498261701519,"drop":8449337010140951690}
names=("core::array::iter::impl-IntoIterator-for-T-N::into_iter","core::array::iter::impl-Iterator-for-IntoIter-T-N::next","core::array::iter::impl-Drop-for-IntoIter-T-N::drop")
for (key,ident),name in zip(expected.items(),names):
    assert (f"\titem={ident}\t") in core[name]
    assert call_records(origin).count(ident)==2
    assert call_records(probe).count(ident)==1
for name in ("core::array::iter::IntoIter","core::array::iter::Window","core::slot::Slot","core::option::Option"):
    assert f"definition={name}\titem=" in data("core-family.mir.txt")
assert re.search(r"^type_terms=.*\b7\b",origin,re.M)
assert re.search(r"^type_terms=.*\b7\b",probe,re.M)
known={}
for rec in data("core.symbols.tsv").splitlines():
    kind,num,name=rec.split("\t",2)
    if kind=="F":
        k=int(num)
        if k in known:assert known[k]==name
        known[k]=name
report={"original_iterator_call_counts":{k:call_records(origin).count(i) for k,i in expected.items()},
        "probe_iterator_call_counts":{k:call_records(probe).count(i) for k,i in expected.items()},
        "actual_ids":expected,"exact_instantiation":"[u32;7]",
        "core_functions":{name:{"calls":[{"id":v,"target":known.get(v),"sites":n} for v,n in collections.Counter(call_records(body)).items()],
                                 "typed_statements":int(re.search(r"^total_statements=(\d+)$",body,re.M)[1])}
                           for name,body in core.items()},
        "target_status":"not emitted; measured generic layout and destructors need target-aware Core specialization"}
print(json.dumps(report,indent=2,sort_keys=True))
