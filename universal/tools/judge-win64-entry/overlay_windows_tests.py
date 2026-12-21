# SPDX-License-Identifier: Apache-2.0
"""Reuse exact original test fixtures on the private real Win64 test entry."""
from pathlib import Path
import hashlib,subprocess,sys
tree=Path(sys.argv[1]).resolve()
root=tree/"antt/kernels/judge/src"
tool=Path(__file__).resolve().parent
door=root/"door.rs"
# Pin the Git blob, independent of Windows checkout newline conversion.
source=subprocess.check_output(["git","-C",str(tree),"show","HEAD:antt/kernels/judge/tests/door.rs"])
sha=hashlib.sha1(b"blob "+str(len(source)).encode()+b"\0"+source).hexdigest()
assert sha=="2af57e02f958f4ac5d396ef3d0062132729ff4c0",sha
src=source.decode()
use="use antt_judge::{Door, Kernel};"
old="""        if !self.door.exchange(frame, floor, &mut answer) {
            return Answer::NoFrame;
        }"""
assert src.count(use)==src.count(old)==1
src=src.replace(use,"""use super::Door;
struct Kernel(super::Kernel);
impl Kernel {
    fn open() -> Self {
        if std::env::var_os("RATTLE_WINDOWS_FULL_PROTOCOL").is_some() {
            Self(super::Kernel::open_windows_full_protocol_fixture())
        } else {
            Self(super::Kernel::open_windows_fixture())
        }
    }
    fn connect(&self) -> Door { self.0.connect() }
}""")
src=src.replace(old,"""        let kept=self.door.exchange(frame,floor,&mut answer);
        let hex=|v: &[u8]|v.iter().map(|b|format!("{b:02x}")).collect::<String>();
        if std::env::var_os("RATTLE_WINDOWS_WIRE_RECEIPT").is_some() {
            println!("native_capacity_wire {} {} {}",kept,hex(frame),hex(&answer));
        }
        if !kept { return Answer::NoFrame; }""")
(root/"windows_original_wire.rs").write_text(src,encoding="utf-8")
with door.open("a",encoding="utf-8") as f:
    f.write('\n#[cfg(all(test,target_os="windows"))]\n#[path="windows_original_wire.rs"]\nmod windows_original_wire;\n')
base_probe=tool.parent/"judge-owner-lifecycle"/"probe.rs"
local_probe=tree/"windows-lifecycle-input.rs"
original=base_probe.read_text()
assert original.count("Kernel::open()")==3
local_probe.write_text(original.replace("Kernel::open()","Kernel::open_windows_fixture()"),encoding="utf-8")
subprocess.run([sys.executable,str(tool.parent/"judge-owner-lifecycle"/"overlay.py"),str(tree),str(local_probe)],check=True)
local_probe.unlink()
