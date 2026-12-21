#!/usr/bin/env python3
import hashlib
from pathlib import Path
from zipfile import ZipFile

ATTEMPTS = {"export":{"run":50860597253,"status":2,"store":"armCoreSemFailureB64","arm":{"id":17464045671,"size":8325,"sha":"ca012087d5c067233868e66026f3cc724514a4926085df8acc1e17e70a1e2fbf"},"x64":{"id":17463816070,"size":8342,"sha":"220c233ebbb19c9cfbc44b03c8753fda8d6d6d3dbc9605386de1502c356d0dbc"}},"step_limit":{"run":50860803331,"status":3,"store":"armCoreSemStepLimitB64","arm":{"id":17464205553,"size":8279,"sha":"7ad6b61168b6d1cee5c18501f11cfc61e6a9d4a233fe5545c3ed1feeec94de5a"},"x64":{"id":17463771436,"size":8298,"sha":"a51d9aff2053a65f97aec63734525445ac0bea360f68e605884b802419f46791"}}}
for kind, attempt in ATTEMPTS.items():
    for arch, side in [("aarch64", "arm"), ("x86_64", "x64")]:
        item = attempt[side]
        path = Path(f"{kind}-{arch}.zip")
        raw = path.read_bytes()
        assert len(raw) == item["size"] and hashlib.sha256(raw).hexdigest() == item["sha"]
        with ZipFile(path) as z:
            assert z.testzip() is None
            status = f'{attempt["status"]}\n'.encode()
            assert z.read("exit.status") == z.read("observations.status") == status
            assert z.read("portable/observations.stdout") == b""
            assert z.read("host.txt").splitlines()[0].split()[-1] == arch.encode()
            if kind == "export":
                message = z.read("diagnostics.stderr") + z.read("diagnostics.stdout")
                assert b"Observation" in message and b"21 declaration(s) admitted, 1 rejected" in message
            else:
                assert b"stopped at the step limit (50000000 steps a task" in z.read("observations.stderr")
        print(path, "verified original failure", attempt["status"], item["sha"])
