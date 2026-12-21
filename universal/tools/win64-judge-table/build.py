"""Pin project blobs and build a native test projection, never modify any kernel file."""
import hashlib
from pathlib import Path
import subprocess
import sys

def git_blob(path, expected):
    data = subprocess.check_output(["git", "show", "HEAD:" + path])
    digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if digest != expected: raise ValueError((path, digest, expected))
    return data

def cut(text, first, last):
    if text.count(first) != 1 or text.count(last) != 1: raise ValueError((first, last))
    a, b = text.index(first), text.index(last)
    if not a < b: raise ValueError((first, last))
    return text[a:b]

raw = git_blob("antt/kernels/judge/src/raw.rs", "82ede8ca0d5a68c4d1ff4817ff4511052cad45fd").decode("utf-8")
terms = git_blob("antt/kernels/judge/src/term.rs", "fc1372c412bdd1337623dde53104e1dc1b0bf9e5").decode("utf-8")
fixture = git_blob("antt/kernels/judge/tests/door.rs", "2af57e02f958f4ac5d396ef3d0062132729ff4c0")
pieces = [
    cut(raw, "/// What threads write, on cache lines of its own.", "/// An array of `u32` that threads extend"),
    cut(raw, "/// Zeroed address space for `len` values", "/// The same in bytes, at the address"),
    cut(raw, "/// A zeroed table whose pages", "impl<T> Drop for Table<T>"),
    cut(terms, "const DOORS: usize = 32;", "pub struct Terms {"),
    "impl Terms {\n",
    cut(terms, "    /// Reserves a batch of places in the table.", "\n}\n\n/// What a thread keeps between its builders."),
    "\n}\nimpl Builder<'_> {\n",
    cut(terms, "    /// Takes hold of the table, with room for a new node.", "    /// What `make` gives, which is a function of the key."),
    cut(terms, "    /// The node that `same` accepts;", "    /// The draft's nodes last,"),
    "\n}\n",
]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
(out / "original.rs").write_text("".join(pieces), encoding="utf-8")
(out / "door-fixture.bin").write_bytes(fixture)
(out / "probe.rs").write_bytes(Path(__file__).with_name("probe.rs").read_bytes())
print(f"fixture_sha256={hashlib.sha256(fixture).hexdigest()} fixture_bytes={len(fixture)}")
