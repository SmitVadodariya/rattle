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
subprocess.run([sys.executable,str(root/"universal/tools/judge-room-capacity/record_linux_wire.py"),str(root)],check=True)
(tests/"windows_ordinary.rs").write_bytes((Path(__file__).resolve().parent/"ordinary.rs").read_bytes())
