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
m=source("antt/kernels/judge/src/machine.rs","db2d8a7ba46caea1998843e30339a530471df545").decode()
assert "used_limb_count(out.iter().map(Cell::get))" in m
assert "wide_limb_start(self.top)" in m
assert "finish_fresh_metadata(self.top, at, header.0, |cell, word| self.word(cell).set(word));" in m
assert "matching_row_hint(row, told, h)" in m and "matching_parts(parts.0.iter()" in m
arena=source("antt/kernels/judge/src/windows_span.rs","7630ed59e2881a6018a53bddae47aacaf98649eb")
bounds=source("antt/kernels/judge/src/room_bounds.rs","75bc1126a93958b1e0572c0dd8943e5cc600f719")
placement=source("antt/kernels/judge/src/heap_placement.rs","0413909fdd136191e9516f3b9bd0ef1e411fe019")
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
(out/"probe.rs").write_bytes(arena+b'\nmod value;\nmod room_bounds;\nmod heap_placement;\n#[cfg(test)]\nmod lookup_test;\n')
for n in ["lookup_test.rs"]:
    (out/n).write_bytes(Path(__file__).with_name(n).read_bytes())
print(f"actual_wide_input_bytes={len(input)} actual_wide_sha256={hashlib.sha256(input).hexdigest()}")
