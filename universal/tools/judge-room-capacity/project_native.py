# SPDX-License-Identifier: Apache-2.0
"""Pin and extract real geometry plus candidate capacity; no Machine is run on Win64."""
import hashlib
from pathlib import Path
import subprocess
import sys

paths={
    "raw":("antt/kernels/judge/src/raw.rs","284e48e885f7e4b2318259fbac7f1f07efd020d9"),
    "machine":("antt/kernels/judge/src/machine.rs","5793046a0c1728ee9b05162a96279378bb514ffd"),
    "value":("antt/kernels/judge/src/value.rs","c4f1461a10b99a08dfa7c2ecb59d0c66a69d0939"),
    "span":("antt/kernels/judge/src/windows_span.rs","3a28c399dbde0c3877d06b0bf4dd458e90575413"),
}
def read(id):
    path,expected=paths[id]
    b=subprocess.check_output(["git","show","HEAD:"+path])
    actual=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if actual!=expected: raise ValueError((path,expected,actual))
    return b.decode()
def slice_source(t,a,b):
    assert t.count(a)==t.count(b)==1, (a,b)
    start,end=t.index(a),t.index(b)
    assert start<end,(a,b)
    return t[start:end]
def find_line(text,start):
    hits=[s for s in text.splitlines() if s.startswith(start)]
    if len(hits)!=1: raise ValueError((start,hits))
    return hits[0]+"\n"
r,m,v,span=map(read,["raw","machine","value","span"])
assert ".all().len()" not in m
geometry=(
    find_line(v,"pub const PLACE:")+
    "".join(find_line(m,s) for s in ["const STACK:","const MAX_ROWS:","const HASH:","const BRIEF:"])+
    slice_source(m,"pub struct Memory {","type Noted<'h, T>")+
    slice_source(m,"fn initial_heap_marker(","impl<'h> Machine<'h> {")
)
room=(
    slice_source(r,"/// So many words of a room, and of what is mapped past its end","/// Words for one thread at a time, zero at first; a power of two of them.")+
    slice_source(r,"/// A borrow of them, in which a place is cut to their number.","impl Cells {")+
    slice_source(r,"impl<'h> Room<'h> {","/// The whole pages between two addresses.")
)
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
(out/"original_geometry.rs").write_text(geometry,encoding="utf-8")
(out/"original_room.rs").write_text(room,encoding="utf-8")
(out/"native_capacity.rs").write_text(span+"\n#[cfg(test)]\nmod capacity_test;\n",encoding="utf-8")
(out/"capacity_test.rs").write_bytes(Path(__file__).with_name("capacity_test.rs").read_bytes())
for name,(path,sha) in paths.items():
    print(f"{name} {path} {sha}")
