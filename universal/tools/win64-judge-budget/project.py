# SPDX-License-Identifier: Apache-2.0
"""Compile the actual checked-in Windows budget module and entry branches, not a Judge."""
import hashlib
from pathlib import Path
import subprocess
import sys

BASE = "557f642fbc6eef1b9487b50ba9ad5add2414252c"
def source(path, ref="HEAD"):
    return subprocess.check_output(["git", "show", ref + ":" + path]).decode("utf-8")

def blob(text):
    data=text.encode("utf-8")
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

door_path = "antt/kernels/judge/src/door.rs"
current = source(door_path)
baseline = source(door_path, BASE)
if blob(baseline) != "626765f7363146a36ae742ac48f23be21205be07":
    raise ValueError("original Door drifted")
start = "    pub fn open() -> Kernel {"
end = "    pub fn connect"
head = "    pub fn exchange(&mut self, frame: &[u8], floor: usize, answer: &mut Vec<u8>) -> bool {"
tail = "        let (told, last, from)"
def cut(text, a, b):
    if text.count(a)!=1 or text.count(b)!=1: raise ValueError((a,b))
    return text[text.index(a):text.index(b)]
opening = cut(current,start,end)
no_session = cut(current,head,tail)
assert no_session == cut(baseline,head,tail)
assert current.replace(opening,cut(baseline,start,end)) == baseline, "tracked Door changes outside open"
budget = source("antt/kernels/judge/src/windows_budget.rs")
limit = source("antt/kernels/judge/src/limit.rs")
assert "    Memory = 7,\n" in limit
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
(out/"windows_budget.rs").write_text(budget,encoding="utf-8")
(out/"entry.rs").write_text(
    "impl Kernel {\n" + opening + "}\nimpl Door {\n" + no_session +
    '        panic!("production frame/verification is not in this test projection");\n    }\n}\n',
    encoding="utf-8",
)
(out/"verify.rs").write_bytes(Path(__file__).with_name("verify.rs").read_bytes())
print(f"original_Door={blob(baseline)} candidate_Door={blob(current)} budget_module={blob(budget)}")
