# SPDX-License-Identifier: Apache-2.0
"""Pin and build original wide-limb/parts methods with a scoped Windows arena."""
import hashlib,subprocess,sys
from pathlib import Path
def source(path,expected):
    data=subprocess.check_output(["git","show","HEAD:"+path])
    actual=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    if actual!=expected: raise ValueError((path,actual,expected))
    return data
def text(path,expected):
    return source(path,expected).decode("utf-8")
def part(s,first,last):
    assert s.count(first)==s.count(last)==1,(first,last)
    a,b=s.index(first),s.index(last)
    assert a<b
    return s[a:b]
v=text("antt/kernels/judge/src/value.rs","c6f3667721fe31eae1b31f698f419d66664f6eb3")
m=text("antt/kernels/judge/src/machine.rs","6218ba174bec39db52261714369af409f2df0560")
b=source("antt/kernels/judge/src/room_bounds.rs","75bc1126a93958b1e0572c0dd8943e5cc600f719")
s=source("antt/kernels/judge/src/windows_span.rs","b053d197210641f5a714231ea0a82fd3d128556c")
input=source("antt/kernels/judge/tests/door.rs","2af57e02f958f4ac5d396ef3d0062132729ff4c0")
kind=part(v,"macro_rules! kinds {","\nimpl Kind {\n")+part(v,"kinds! {","pub const OPEN:")
val=(
    "impl Val {\n"
    +part(v,"    pub const MAX_NAT: u64", "    pub const fn imm(")
    +part(v,"    pub fn nat(n: u64)", "    pub const fn dim(")
    +part(v,"    pub(crate) const fn object", "    /// The offset of an object;")
    +part(v,"    pub fn payload(self)", "    pub fn as_imm(self)")
    +"}\n"
)
value=part(v,"#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug, Default)]","/// The immediates of") # exact Val and Tag
value+=kind+val+v[v.index("/// An object's first word:"):]
methods=(
    part(m,"fn mix(h: u64", "/// Index and value of the initial terminal heap marker")
    +"impl<'h> Machine<'h> {\n"
    +part(m,"    pub fn parts(&self, v: Val)", "    /// What a waiting value came to")
    +part(m,"    /// The numeral of these limbs", "    /// The object whose parts have just been written")
    +"}\n"
)
assert ".all()" not in methods
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
(out/"fixture.bin").write_bytes(input)
(out/"value.rs").write_text(value,encoding="utf-8")
(out/"room_bounds.rs").write_bytes(b)
(out/"tracked_methods.inc").write_text(methods,encoding="utf-8")
(out/"probe.rs").write_bytes(s+b'\nmod room_bounds;\nmod value;\n#[cfg(test)]\nmod native_wide_test;\n')
(out/"native_wide_test.rs").write_bytes(Path(__file__).with_name("native_wide_test.rs").read_bytes())
print(f"real_input_bytes={len(input)} real_input_sha256={hashlib.sha256(input).hexdigest()}")
