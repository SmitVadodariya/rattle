"""Disposable test projection; production sources are byte-pinned and never committed modified."""
import pathlib, subprocess, sys
root=pathlib.Path(sys.argv[1]).resolve()
base=pathlib.Path(__file__).resolve().parent
def pinned(path,sha):
    full=root/path
    actual=subprocess.check_output(["git","hash-object",str(full)],text=True).strip()
    if actual!=sha: raise ValueError((path,actual,sha))
    return full,full.read_text()
d,ds=pinned("antt/kernels/judge/src/door.rs","626765f7363146a36ae742ac48f23be21205be07")
t,ts=pinned("antt/kernels/judge/src/term.rs","fc1372c412bdd1337623dde53104e1dc1b0bf9e5")
_,pub=pinned("antt/kernels/judge/tests/door.rs","2af57e02f958f4ac5d396ef3d0062132729ff4c0")
mark="fn a_definition_is_admitted_at_its_type_alone()"
end="\n#[test]\n#[cfg(target_os = \"linux\")]\nfn a_frame_with_no_limits"
assert pub.count(end)==1 and pub.count(mark)==1
pub=pub[pub.index("enum T {"):pub.index(end)]
# Only test harness plumbing changes: all four real requests and assertions unchanged.
pub=pub.replace("#[test]\n"+mark,"pub(super) fn run_original_case()")
marker="        // (past the class and the cost's four numbers; the ids are small)"
assert pub.count(marker)==1
pub=pub.replace(marker,"        super::between(&self.door,frame,&answer);\n"+marker)
(out:=d.parent/"door"/"gate_owned").mkdir(parents=True,exist_ok=True)
(out/"original-public.inc").write_text("use super::super::{Door, Kernel};\n"+pub)
(out/"mod.rs").write_bytes((base/"ownership.rs").read_bytes())
d.write_text(ds+"\n#[cfg(test)]\nmod gate_owned;\n")
t.write_text(ts+"\n#[cfg(test)] impl Pen {pub(crate) fn owner_probe_state(&self)->(bool,usize){(self.draft.open,self.reserved)}}\n#[cfg(test)] impl Terms {pub(crate) fn owner_probe_taken(&self)->usize{self.taken.0.load(Relaxed)}}\n")
