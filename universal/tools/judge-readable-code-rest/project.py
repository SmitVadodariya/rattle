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
m=source("antt/kernels/judge/src/machine.rs","5aef36930ebd191e17c1b532097b3db30d7c4845").decode()
assert "used_limb_count(out.iter().map(Cell::get))" in m
assert "wide_limb_start(self.top)" in m
assert "finish_fresh_metadata(self.top, at, header.0, |cell, word| self.word(cell).set(word));" in m
assert "self.heap.range(header_at..at)[0].get()" in m
assert "let route = route_tables(first, youngest, self.born, h" in m
assert "self.hot.put(row, h, known);" in m
limits=source("antt/kernels/judge/src/limit.rs", "52a78ca9f4d80d03c87c20584be9dc67f52d07dc").decode()
lim_at=limits.index("/// What unwinds when a limit")
lim_end=limits.index("\n#[cold]",lim_at)
assert "Memory = 7" in limits[lim_at:lim_end] and "const LASTS: u64 = 1 << 48;" in m
arena=subprocess.check_output(["git","show","HEAD:antt/kernels/judge/src/windows_span.rs"])
assert b"struct NativeCodeArena" in arena and b"fn rest_code_readable<R>(" in arena
assert "self.reset();\n        self.idle = IDLE + 1;\n        self.reset();" in m
assert "let needed = 4 * self.top > self.committed;" in m
assert "release(&self.heap.all()[words.min(self.committed)..self.committed]);" in m
assert "end + (end / 2).clamp(AHEAD / 16, AHEAD)" in m
assert "match room - 64" in m
assert "release(&table.rows.all()[1 << bits.min(table.most)..1 << table.most]);" in m
assert "table.clear(FIRST);" in m
assert "(USUAL, NEAR + 2)" in m and "(IDLE, FAR)" in m
assert "const FIRST: u32 = 10;" in m and "const NEAR: u32 = 14;" in m and "const FAR: u32 = 20;" in m
assert "_ if (self.bits, self.taken) == (bits, 0) => {}" in m
candidate_ref = subprocess.check_output(["git","rev-parse","HEAD"]).decode().strip()
print(f"native_candidate={candidate_ref} arena_sha256={hashlib.sha256(arena).hexdigest()}")
bounds=source("antt/kernels/judge/src/room_bounds.rs","75bc1126a93958b1e0572c0dd8943e5cc600f719")
placement=source("antt/kernels/judge/src/heap_placement.rs","0413909fdd136191e9516f3b9bd0ef1e411fe019")
route=source("antt/kernels/judge/src/heap_tables.rs","17af003e1e8d856e05d5ee48fa0024908885ac8a")
orig_code=source("antt/kernels/judge/src/code.rs","0a4af2a9e5e05ba4560219b4714dc49933319983").decode()
op_begin=orig_code.index("macro_rules! instructions")
op_end=orig_code.index("/// How `NATIVE` goes:",op_begin)
fixed=next(line for line in orig_code.splitlines() if line.startswith("pub const FIXED:"))
assert "release(&self.text.all()[(USUAL / 8).min(self.code)..self.code]);" in m
assert "self.ends[0].0 += std::mem::take(&mut self.charged);" in m
assert "self.put_code(&crate::code::FIXED);" in m
prefix=cut(v,"#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug, Default)]","/// The immediates of")
kind=cut(v,"macro_rules! kinds {","\nimpl Kind {\n")+cut(v,"kinds! {","pub const OPEN:")
val=("impl Val {\n"+cut(v,"    pub const MAX_NAT: u64","    pub const fn imm(")+cut(v,"    pub(crate) const fn object","    /// The offset of an object;")+cut(v,"    pub fn payload(self)","    pub fn as_imm(self)")+"}\n")
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
(out/"code.rs").write_text(orig_code[op_begin:op_end]+"\n"+fixed+"\n",encoding="utf-8")
(out/"value.rs").write_text(prefix+kind+val+v[v.index("/// An object's first word:"):],encoding="utf-8")
(out/"room_bounds.rs").write_bytes(bounds)
(out/"heap_placement.rs").write_bytes(placement)
(out/"heap_tables.rs").write_bytes(route)
(out/"limit.rs").write_text(limits[lim_at:lim_end], encoding="utf-8")
(out/"windows_span.rs").write_bytes(arena)
(out/"probe.rs").write_bytes(arena+b'\nmod value;\nmod room_bounds;\nmod heap_placement;\nmod heap_tables;\nmod limit;\nmod code;\n#[cfg(test)]\nmod code_native_test;\n')
for n in ["code_native_test.rs"]:
    (out/n).write_bytes(Path(__file__).with_name(n).read_bytes())
print("pinned_original_opcodes_and_fixed=true")
