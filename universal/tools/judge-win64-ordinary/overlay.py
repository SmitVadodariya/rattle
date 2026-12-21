# SPDX-License-Identifier: Apache-2.0
"""Observe original wire cases with the ordinary linked library."""
import subprocess,hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
tests=root/"antt/kernels/judge/tests"
data=subprocess.check_output(["git","-C",str(root),"show","HEAD:antt/kernels/judge/tests/door.rs"])
sha=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
assert sha=="2af57e02f958f4ac5d396ef3d0062132729ff4c0",sha
(tests/"door.rs").write_bytes(data)
before="""        if !self.door.exchange(frame, floor, &mut answer) {
            return Answer::NoFrame;
        }"""
after="""        let kept = self.door.exchange(frame, floor, &mut answer);
        if std::env::var_os("RATTLE_TRACE_ORDINARY_WIRE").is_some() {
            let bytes = |v: &[u8]| v.iter().map(|b| format!("{b:02x}")).collect::<String>();
            println!("native_capacity_wire {} {} {}", kept, bytes(frame), bytes(&answer));
        }
        if !kept {
            return Answer::NoFrame;
        }"""
src=data.decode()
assert src.count(before)==1
(tests/"door.rs").write_bytes(src.replace(before,after).encode())
(tests/"windows_ordinary.rs").write_bytes((Path(__file__).resolve().parent/"ordinary.rs").read_bytes())
