# SPDX-License-Identifier: Apache-2.0
"""Project the exact tracked stack caller bodies; native test never starts the Judge."""
import hashlib, subprocess, sys
from pathlib import Path
def git(path,expected):
    b=subprocess.check_output(["git","show","HEAD:"+path])
    actual=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if actual!=expected: raise ValueError((path,expected,actual))
    return b
machine=git("antt/kernels/judge/src/machine.rs","427627fd178144fb9539176f7a755ab6ba3fe7f6").decode()
span=git("antt/kernels/judge/src/windows_span.rs","3e6bb5b28c95c53885a9bbe3575955ee38388e7f")
bounds=git("antt/kernels/judge/src/room_bounds.rs","51d118894ec4471d0a7ff9f288e479070e6e055a")
fixture=git("antt/kernels/judge/tests/door.rs","2af57e02f958f4ac5d396ef3d0062132729ff4c0")
prefix="    /// What was pushed since `sp` was `from`."
suffix="    /// An environment of these values, the outermost first."
assert machine.count(prefix)==machine.count(suffix)==1
a,b=machine.index(prefix),machine.index(suffix)
assert a<b
body=machine[a:b]
assert ".all()" not in body and "self.stack.range(from..to)" in body
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
(out/"caller.inc").write_text("impl<'h> Machine<'h> {\n"+body+"\n}\n",encoding="utf-8")
(out/"probe.rs").write_bytes(span+b'\nmod room_bounds;\n#[cfg(test)]\nmod bounded_stack_test;\n')
(out/"room_bounds.rs").write_bytes(bounds)
(out/"bounded_stack_test.rs").write_bytes(Path(__file__).with_name("bounded_stack_test.rs").read_bytes())
(out/"fixture.bin").write_bytes(fixture)
print(f"real_input_sha256={hashlib.sha256(fixture).hexdigest()} real_input_bytes={len(fixture)}")
