"""Witness activation of the typed convenience path on the real long-list inputs."""
import json
import re
import sys
from pathlib import Path
import capture
import heap_unary_bounded_sets as original
old_overlay = original.profile_overlay

def overlay():
    old_overlay()
    root = original.SRC
    def edit(p, a, b): capture.rewrite(root,p,a,b)
    m,n = original.MACHINE, original.NATIVE
    edit(m, "pub struct Machine<'h> {", "pub struct Machine<'h> {\n    pub(crate) additive_hit: [u64; 3],\n    pub(crate) additive_seen: [u32; 16],")
    edit(m, "            top: 0,\n            profile_words: [0; 64],", "            additive_hit: [0; 3],\n            additive_seen: [u32::MAX; 16],\n            top: 0,\n            profile_words: [0; 64],")
    edit(m, "        (self.top, self.sp, self.cp) = (0, self.context, 0);",
         "        (self.top, self.sp, self.cp) = (0, self.context, 0);\n        self.additive_hit = [0; 3];\n        self.additive_seen = [u32::MAX; 16];")
    edit(m, "    pub(crate) fn trace_geometry(&self) {",
         "    pub(crate) fn trace_geometry(&self) {\n        eprintln!(\"typed_add_shape accepted={} consumed={} finished={}\", self.additive_hit[0], self.additive_hit[1], self.additive_hit[2]);")
    edit(n, "        if cases.flags() != v.flags() { return None; }", """        if cases.tag() == Tag::Lam && self.kind(cases) == Kind::Cases && self.header(cases).len() > 0 {
            let id = self.aux(cases);
            if !self.additive_seen.contains(&id)
                && let Some(slot) = self.additive_seen.iter().position(|&it| it == u32::MAX) {
                self.additive_seen[slot] = id;
                let t = Tm(id);
                let lv = Lenv::of(self.part(cases, 0));
                eprintln!("typed_add_site cases={} flags={} vflags={} first_flags={} fields={} held={} levels={} closed={}", id,cases.flags(),v.flags(),self.part(v,0).flags(),self.header(cases).len(),lv.held().0,lv.levels().0,self.terms.closed(t));
                if let Some((elim, args)) = self.terms.app(t)
                    && args.len() == 3 {
                    let (binders,body) = self.terms.lams(args[2]);
                    eprintln!("typed_add_method cases={} elim={:?} base={:?} binders={} body={:?}",id,self.terms.node(elim),self.terms.node(args[1]),binders,self.terms.node(body));
                    if let Some((f, [left,right])) = self.terms.app(body) {
                        eprintln!("typed_add_args cases={} head={:?} left={:?} right={:?} lmask={} lloose={}",id,self.terms.node(f),self.terms.node(*left),self.terms.node(*right),self.terms.mask(*left),self.terms.loose(*left));
                        if let Some((d, _))=self.terms.def(f) {
                            eprintln!("typed_add_def cases={} interface={} native={}",id,self.reads.has(Read::Interface,d.0),self.g.def(d).native.load(std::sync::atomic::Ordering::Relaxed));
                        }
                    }
                }
            }
        }
        if cases.flags() != v.flags() { return None; }""")
    edit(n, "        let (nil, cons, add, left) = self.add_fold_shape(cases)?;",
         "        let (nil, cons, add, left) = self.add_fold_shape(cases)?;\n        self.additive_hit[0] += 1;")
    edit(n, "            did_add = true;\n            current = tail;",
         "            self.additive_hit[1] += 1;\n            did_add = true;\n            current = tail;")
    edit(n, "        if did_add { self.answered(add); }",
         "        self.additive_hit[2] += 1;\n        if did_add { self.answered(add); }")

def main():
    original.profile_overlay = overlay
    code = original.main()
    out = Path(sys.argv[1]).resolve()
    text = (out/"profile"/"actual.log").read_text(encoding="utf-8",errors="replace")
    rows = [dict(accepted=int(a),consumed=int(b),finished=int(c)) for a,b,c in
        re.findall(r"typed_add_shape accepted=(\d+) consumed=(\d+) finished=(\d+)", text)]
    (out/"typed-additive-activation.json").write_text(json.dumps(rows,indent=2)+"\n", encoding="utf-8")
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name!="SHA256SUMS")
    (out/"SHA256SUMS").write_bytes("".join(f"{capture.digest(p)}  {p.relative_to(out).as_posix()}\n" for p in files).encode())
    print("Actual typed additive activation:", rows)
    receipt = json.loads((out/"summary.json").read_text(encoding="utf-8"))
    expected = [299999, 299999, 99999, 99999, 99999, 99999]
    finished = [r["consumed"] for r in rows if r["finished"]]
    return int(code != 0 or receipt["baseline_exit"] != 0 or receipt["profile_exit"] != 0
               or receipt["frames"] != 93 or not receipt["complete_io"]
               or finished != expected
               or any(r["finished"] not in (0, 1) or r["finished"] != r["accepted"]
                      or (r["finished"] == 0 and r["consumed"] != 0) for r in rows))
if __name__ == "__main__": raise SystemExit(main())
