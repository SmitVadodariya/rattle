# SPDX-License-Identifier: Apache-2.0
"""Observe actual upstream door replies in disposable worktrees only."""
from pathlib import Path
import hashlib,sys
file=Path(sys.argv[1])/"antt/kernels/judge/tests/door.rs"
data=file.read_bytes()
sha=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
assert sha=="2af57e02f958f4ac5d396ef3d0062132729ff4c0",sha
src=data.decode()
a="""        if !self.door.exchange(frame, floor, &mut answer) {
            return Answer::NoFrame;
        }"""
b="""        let kept = self.door.exchange(frame, floor, &mut answer);
        let bytes = |v: &[u8]| v.iter().map(|b| format!("{b:02x}")).collect::<String>();
        println!("native_capacity_wire {} {} {}", kept, bytes(frame), bytes(&answer));
        if !kept {
            return Answer::NoFrame;
        }"""
assert src.count(a)==1
file.write_text(src.replace(a,b),encoding="utf-8")
