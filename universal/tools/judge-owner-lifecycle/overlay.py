# SPDX-License-Identifier: Apache-2.0
"""Apply cfg(test) observations to an isolated pinned Linux worktree only."""
import pathlib
import sys

tree = pathlib.Path(sys.argv[1])
overlay = pathlib.Path(sys.argv[2])
src = tree / "antt/kernels/judge/src"
door = src / "door.rs"
term = src / "term.rs"
original = door.read_text()
anchor = """            if cost.1 > 1 << 22 {
                m.reset();
            }"""
replacement = """            let reset = cost.1 > 1 << 22;
            #[cfg(test)]
            let reset = reset || lifecycle_probe::armed();
            if reset {
                #[cfg(test)]
                lifecycle_probe::before_reset(m, &self.buf.pen, out);
                m.reset();
            }"""
assert original.count(anchor) == 1
assert not (src / "lifecycle_probe.rs").exists()
door.write_text(original.replace(anchor, replacement) +
                '\n#[cfg(test)]\n#[path = "lifecycle_probe.rs"]\nmod lifecycle_probe;\n')
(src / "lifecycle_probe.rs").write_bytes(overlay.read_bytes())
with term.open("a") as f:
    f.write("""
#[cfg(test)]
impl Pen {
    pub(crate) fn lifecycle_probe_snapshot(&self) -> (bool, usize) {
        (self.draft.open, self.reserved)
    }
}
#[cfg(test)]
impl Terms {
    pub(crate) fn lifecycle_probe_taken(&self) -> usize {
        self.taken.0.load(Relaxed)
    }
}
""")
