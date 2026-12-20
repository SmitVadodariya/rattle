#!/usr/bin/env python3
"""Keep only the exact stage-four binary and its exact companion image."""
import hashlib
import os
from pathlib import Path
import stat
import sys
import zipfile

ZIP_SHA = "2a2e04985cff61597590f24cbd06e8996169e87b43b81a50c9d58ada544c9257"
MEMBERS = {
    "rattle-stage4": (111869920, "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0"),
    "antt-musl-image": (58834976, "9980da911864f150123f594c692a61f4950289f77c9c538c1fda1681ffd30e01"),
}

def exact_install(source: Path, output: Path) -> None:
    if output.is_symlink() or not output.is_dir() or any(output.iterdir()):
        raise ValueError("destination must be a fresh, plain directory")
    with source.open("rb") as f:
        if os.fstat(f.fileno()).st_size != 72041797 or hashlib.file_digest(f, "sha256").hexdigest() != ZIP_SHA:
            raise ValueError("ZIP transport does not match accepted GitHub run")
    with zipfile.ZipFile(source) as z:
        evidence = {"link-inputs.sha256", "stage4-sha256.txt", "functional/results.tsv"}
        evidence.update(f"functional/{p}.{ext}" for p in ("alias", "unit") for ext in ("elf", "stdout", "stderr"))
        names = [*MEMBERS, *evidence]
        if len(z.namelist()) != len(names) or set(z.namelist()) != set(names):
            raise ValueError("unexpected transport members")
        for note, sha in {
                "link-inputs.sha256": "e9ea36a265e7a9b818855d9d93f16921c833796cc86cec54ab2b7902bfff0b1f",
                "functional/results.tsv": "04185780addfb3991c650162904a4896d9b1489694c082948d5f60318ae5651f",
        }.items():
            if z.getinfo(note).file_size > 20000 or hashlib.sha256(z.read(note)).hexdigest() != sha:
                raise ValueError("incorrect accepted evidence: " + note)
        want = "".join(f"{s}  {name}\n" for name, (_,s) in MEMBERS.items()).encode()
        if z.getinfo("stage4-sha256.txt").file_size != len(want) or z.read("stage4-sha256.txt") != want:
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
            path.chmod(0o555 if name == "rattle-stage4" else 0o444)
            print(f"{d}  {name}")
    print(f"{ZIP_SHA}  accepted-stage4.zip")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("expected: archived-stage4.zip fresh-target-directory")
    exact_install(Path(sys.argv[1]), Path(sys.argv[2]))
