#!/usr/bin/env python3
"""Keep only the exact stage-three binary and its exact companion image."""
import hashlib
import os
from pathlib import Path
import stat
import sys
import zipfile

ZIP_SHA = "6c21637428285ecc975650f8c09e180191a305c1d785122239e2798a2d26daa9"
MEMBERS = {
    "rattle-stage3": (108797104, "3766975e477db29a75ae4b765d91fe4ec3094f4bcc62986fa131cce1e2accda5"),
    "antt-musl-image": (58834976, "9980da911864f150123f594c692a61f4950289f77c9c538c1fda1681ffd30e01"),
}

def exact_install(source: Path, output: Path) -> None:
    if output.is_symlink() or not output.is_dir() or any(output.iterdir()):
        raise ValueError("destination must be a fresh, plain directory")
    with source.open("rb") as f:
        if os.fstat(f.fileno()).st_size != 66635256 or hashlib.file_digest(f, "sha256").hexdigest() != ZIP_SHA:
            raise ValueError("ZIP transport does not match accepted GitHub run")
    with zipfile.ZipFile(source) as z:
        if len(z.namelist()) != 3 or set(z.namelist()) != {*MEMBERS, "stage3-sha256.txt"}:
            raise ValueError("unexpected transport members")
        want = "".join(f"{s}  {name}\n" for name, (_,s) in MEMBERS.items()).encode()
        if z.getinfo("stage3-sha256.txt").file_size != len(want) or z.read("stage3-sha256.txt") != want:
            raise ValueError("incorrect checksum manifest")
        for name, (n, d) in MEMBERS.items():
            info = z.getinfo(name)
            if info.is_dir() or stat.S_ISLNK(info.external_attr >> 16) or info.file_size != n:
                raise ValueError(f"unexpected file shape: {name}")
            h = hashlib.sha256()
            path = output / name
            got = 0
            with z.open(info) as source_member, path.open("xb") as out:
                while block := source_member.read(1024 * 1024):
                    got += len(block)
                    if got > n:
                        raise ValueError(f"expanded length outside bounds: {name}")
                    out.write(block)
                    h.update(block)
            if got != n or h.hexdigest() != d:
                raise ValueError(f"incorrect member digest: {name}")
            path.chmod(0o555 if name == "rattle-stage3" else 0o444)
            print(f"{d}  {name}")
    print(f"{ZIP_SHA}  accepted-stage3.zip")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("expected: archived-stage3.zip fresh-target-directory")
    exact_install(Path(sys.argv[1]), Path(sys.argv[2]))
