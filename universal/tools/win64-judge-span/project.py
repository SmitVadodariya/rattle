# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import hashlib, subprocess, sys
def from_git(path):
    return subprocess.check_output(["git","show","HEAD:"+path])
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
orig=from_git("antt/kernels/judge/src/raw.rs")
assert blob(orig)=="82ede8ca0d5a68c4d1ff4817ff4511052cad45fd"
span=from_git("antt/kernels/judge/src/windows_span.rs")
raw=orig.decode()
def cut(a,b):
    assert raw.count(a)==raw.count(b)==1 and raw.index(a)<raw.index(b)
    return raw[raw.index(a):raw.index(b)]
orig_room=(
    cut("/// So many words of a room, and of what is mapped past its end", "/// Words for one thread at a time, zero at first; a power of two of them.")
    +cut("/// A borrow of them, in which a place is cut to their number.", "impl Cells {")
    +cut("impl<'h> Room<'h> {", "/// The whole pages between two addresses.")
)
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
(dest/"original_room.rs").write_text(orig_room,encoding="utf-8")
(dest/"fixture.bin").write_bytes(orig)
(dest/"windows_span.rs").write_bytes(span)
(dest/"with_unit_tests.rs").write_bytes(span+b'\n#[cfg(test)]\nmod native_tests;\n')
base=Path(__file__).parent
for name in ["native_tests.rs","must_not_escape.rs","must_not_mutate_during_read.rs"]:
    (dest/name).write_bytes((base/name).read_bytes())
print(f"actual_raw_blob={blob(orig)} span_blob={blob(span)} actual_raw_sha256={hashlib.sha256(orig).hexdigest()} actual_raw_bytes={len(orig)}")
