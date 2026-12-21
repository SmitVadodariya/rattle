# SPDX-License-Identifier: Apache-2.0
"""Pin true Machine placement helpers and independent native opaque-owner controls."""
import hashlib,subprocess,sys
from pathlib import Path
def source(path,expected):
    b=subprocess.check_output(["git","show","HEAD:"+path])
    actual=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if actual!=expected: raise ValueError((path,actual,expected))
    return b
def cut(s,first,last):
    assert s.count(first)==s.count(last)==1
    a,b=s.index(first),s.index(last)
    assert a<b
    return s[a:b]
v=source("antt/kernels/judge/src/value.rs","c6f3667721fe31eae1b31f698f419d66664f6eb3").decode()
m=source("antt/kernels/judge/src/machine.rs","555cd780f62cf987d532d46f07730a00e9413ec7").decode()
assert "used_limb_count(out.iter().map(Cell::get))" in m
assert "wide_limb_start(self.top)" in m
assert "finish_fresh_metadata(self.top, at, header.0, |cell, word| self.word(cell).set(word));" in m
arena=source("antt/kernels/judge/src/windows_span.rs","3abefc0173bf3a27971b4c86c672a7d143b598a7")
bounds=source("antt/kernels/judge/src/room_bounds.rs","75bc1126a93958b1e0572c0dd8943e5cc600f719")
placement=source("antt/kernels/judge/src/heap_placement.rs","b5840997a482636f16ae684a3dc180bd5cc3f151")
input=source("antt/kernels/judge/tests/door.rs","2af57e02f958f4ac5d396ef3d0062132729ff4c0")
prefix=cut(v,"#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug, Default)]","/// The immediates of")
kind=cut(v,"macro_rules! kinds {","\nimpl Kind {\n")+cut(v,"kinds! {","pub const OPEN:")
val=("impl Val {\n"+cut(v,"    pub const MAX_NAT: u64","    pub const fn imm(")+cut(v,"    pub(crate) const fn object","    /// The offset of an object;")+cut(v,"    pub fn payload(self)","    pub fn as_imm(self)")+"}\n")
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
(out/"fixture.bin").write_bytes(input)
(out/"value.rs").write_text(prefix+kind+val+v[v.index("/// An object's first word:"):],encoding="utf-8")
(out/"room_bounds.rs").write_bytes(bounds)
(out/"heap_placement.rs").write_bytes(placement)
(out/"windows_span.rs").write_bytes(arena)
(out/"probe.rs").write_bytes(arena+b'\nmod value;\nmod room_bounds;\nmod heap_placement;\n#[cfg(test)]\nmod publication_test;\n')
for n in ["publication_test.rs","must_not_forge.rs"]:
    (out/n).write_bytes(Path(__file__).with_name(n).read_bytes())
print(f"actual_wide_input_bytes={len(input)} actual_wide_sha256={hashlib.sha256(input).hexdigest()}")
