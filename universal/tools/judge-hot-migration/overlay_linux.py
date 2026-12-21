# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import hashlib,subprocess,sys
work=Path(sys.argv[1])
base=Path(__file__).resolve().parent
root=work/"antt/kernels/judge"
mach=root/"src/machine.rs"
prior=mach.read_bytes()
blob=hashlib.sha1(b"blob "+str(len(prior)).encode()+b"\0"+prior).hexdigest()
assert blob=="6c5bb75ee1022cf4d31c1472e7821499ae8f9d60",blob
actual=subprocess.check_output(["git","-C",str(work),"show","HEAD:antt/kernels/judge/tests/door.rs"])
sha=hashlib.sha1(b"blob "+str(len(actual)).encode()+b"\0"+actual).hexdigest()
assert sha=="2af57e02f958f4ac5d396ef3d0062132729ff4c0",sha
for name in ["linux_pinned.rs","real_fixture.rs"]:
    (root/"src"/name).write_bytes((base/name).read_bytes())
(root/"src/fixture.bin").write_bytes(actual)
mach.write_bytes(prior+b'\n#[cfg(test)]\n#[path = "linux_pinned.rs"]\nmod hot_migrate_reference;\n')
