#!/usr/bin/env python3
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

for kind, arch, size, digest in [["ten-gib","aarch64",11820,"ee3a5d3050dffc5dacab7af3ba8da99c7b5f757f9fe1eedc928e7d87b3937c41"],["ten-gib","x86_64",11840,"c9a327ccbebf3aa117d0a19245407b03dba4d96f522f06686b7cf60a9ad149f3"],["untyped-continuation","aarch64",18975,"f2a414cfa37c8a0e5c37dc8b2b0f62421763a7978857aa2da9033ff5046137f0"],["untyped-continuation","x86_64",18989,"4e3dbfede8d5bea81464564bfd6a80aa8945f6a25b39bec78924741b2b7c554c"]]:
    path = Path(f"{kind}-{arch}.zip")
    raw = path.read_bytes()
    assert len(raw) == size and sha256(raw).hexdigest() == digest
    with ZipFile(path) as z:
        assert z.testzip() is None and z.read("exit.status") == b"1\n"
        assert z.read("host.txt").splitlines()[0].split()[-1] == arch.encode()
        if kind == "ten-gib":
            for c in ("branch_entry","choose_false","choose_true"):
                stem = f"cases/{c}."
                assert z.read(stem+"status") == b"3\n" and z.read(stem+"stdout") == b""
                assert b"outgrew the memory limit (10GiB" in z.read(stem+"stderr")
        else:
            for c in ("branch_entry","choose_false","choose_true","import_entry","pass_max","absent_function","zero_fuel"):
                stem = f"cases/{c}."
                assert z.read(stem+"status") == b"2\n" and z.read(stem+"stdout") == b""
            error = z.read("diagnostics.stdout") + z.read("diagnostics.stderr")
            assert b"CannotInfer: in" in error and b"use a typed `let`" in error
    print(path, "original failure boundary verified", digest)
