# SPDX-License-Identifier: Apache-2.0
"""Apply observational test hooks only in a separate known Linux worktree."""
import hashlib
from pathlib import Path
import subprocess,sys
work=Path(sys.argv[1]).resolve()
outer=Path(__file__).resolve().parent
src=work/"antt/kernels/judge/src"
p=src/"machine.rs"
base=p.read_bytes()
def sha(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
assert sha(base)=="5aef36930ebd191e17c1b532097b3db30d7c4845"
fixture=subprocess.check_output(["git","-C",str(work),"show","HEAD:antt/kernels/judge/tests/sessions.txt"])
assert sha(fixture)=="7317e133ab096b60ebb809e02a3972b2deb09fd2"
(s:=src/"far_fixture.txt").write_bytes(fixture)
(src/"far_retention_probe.rs").write_bytes((outer/"far_retention_probe.rs").read_bytes())
m=base.decode()
def change(old,new):
    global m
    assert m.count(old)==1,old
    m=m.replace(old,new)
change("    fn pass_on_rows(&mut self, top: usize) {", """    fn pass_on_rows(&mut self, top: usize) {
        #[cfg(test)]
        far_retention_probe::enter(self, top);""")
change("        self.room_in_far();\n        let (near, far, mut taken)","        self.room_in_far();\n        #[cfg(test)]\n        far_retention_probe::prepared(self);\n        let (near, far, mut taken)")
change("            let ahead = near.at(k + 16).get() >> (64 - far.bits);", """            let observed_ahead = near.at(k + 16).get();
            #[cfg(test)]
            far_retention_probe::original_prefetch_input(k, taken, observed_ahead, near.len());
            let ahead = observed_ahead >> (64 - far.bits);""")
change("        self.near.clear(NEAR);\n        self.born = top;","        self.near.clear(NEAR);\n        self.born = top;\n        #[cfg(test)]\n        far_retention_probe::finished(self);")
p.write_text(m+'\n#[cfg(test)]\n#[path = "far_retention_probe.rs"]\nmod far_retention_probe;\n',encoding="utf-8")
print(f"real_fixture_bytes={len(fixture)} input_sha256={hashlib.sha256(fixture).hexdigest()} pinned_machine={sha(base)}")
