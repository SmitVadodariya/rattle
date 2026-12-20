#!/usr/bin/env python3
"""Import only three already checked public generated sources or sealed Stage 5 core products."""
import hashlib
import re
from pathlib import Path
import stat
import sys
import zipfile

GENERATED_ZIP = "963b966a5279b67b05f457b3c5b65f229081aeb0726dd51a232c467117237b18"
CORE_ZIP = "72b80608c0efc02d133f3045ee885c9ad4e98f13ecd874bec294b1d118fff57f"
GENERATED = {
    "compiler/backend/abi/tables/listings/src/lib.rt": "2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5",
    "compiler/proving/logic-hashes/src/lib.rt": "180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61",
    "compiler/cli/source-hash/src/lib.rt": "0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2",
}
CORE = {
    "core.bodies": "0b3afc83d3168663c1900fc3a91344b5caf3eec4e33765a45cf63d55134c7582",
    "core.interface": "92d491b809f5edd1659909b0862469c425d34cd38e239e80346180b1e60fb72f",
    "core.codegen-interface": "8b9f12f552273e20905a72d6a8b59c8858a3cc97ea36010cb239e3426e61c99b",
    "core.object": "654d3fb140b4b2974481a5c6cf5c937797b44e1e74317f54b4fa27de1ed1e6e6",
}

def digest(f):
    return hashlib.file_digest(f, "sha256").hexdigest()

def check(z, members):
    if len(z.namelist()) != len(members) or set(z.namelist()) != set(members):
        raise ValueError("unexpected archive membership or duplicate")

def extract(z, name, dest, want):
    item = z.getinfo(name)
    if not 0 < item.file_size <= 16*1024**2 or item.is_dir() or stat.S_ISLNK(item.external_attr>>16):
        raise ValueError("unapproved member shape")
    dest.parent.mkdir(parents=True,exist_ok=True)
    h=hashlib.sha256()
    got=0
    with z.open(item) as f, dest.open("xb") as to:
        while data:=f.read(1024*1024):
            got+=len(data)
            if got>item.file_size:
                raise ValueError("unexpected expanded member")
            h.update(data)
            to.write(data)
    if got!=item.file_size or h.hexdigest()!=want:
        raise ValueError("wrong member digest")
    print(f"{want}  {name}")

def restore(mode, archive, out):
    if not archive.is_file() or archive.is_symlink() or not out.is_dir() or out.is_symlink():
        raise ValueError("plain input archive and private staging root required")
    expect, length = {"generated":(GENERATED_ZIP,70924333),"core":(CORE_ZIP,5078897)}[mode]
    with archive.open("rb") as f:
        if archive.stat().st_size!=length or digest(f)!=expect:
            raise ValueError("wrong exact outer archive")
    with zipfile.ZipFile(archive) as z:
        if mode=="generated":
            check(z, [*GENERATED,"stage2/rattle","cargo/x86_64-unknown-linux-musl/release/image"])
            for name, h in GENERATED.items():
                extract(z,name,out/name,h)
        else:
            names={name:"core-products/"+name for name in CORE}
            check(z,[*names.values(),"bodies.time","interface.time","codegen-interface.time",
                     "o3.time","products.sha256","profile.sha256","provenance.txt","terminal.tsv","transport.txt","reference-transport.txt","equality.tsv"])
            if z.read("terminal.tsv")!=b"complete\t0\n":
                raise ValueError("producer incomplete")
            expected=b"".join((k+"\tbyte-identical\n").encode("ascii") for k in ("interface","codegen-interface","bodies","object"))
            if z.read("equality.tsv") != expected:
                raise ValueError("missing core byte-comparison receipt")
            rows={}
            for line in z.read("products.sha256").decode("ascii").splitlines():
                m=re.fullmatch(r"([0-9a-f]{64})  core-products/(core\.[a-z-]+)",line)
                if not m or m.group(2) in rows:
                    raise ValueError("invalid producer manifest")
                rows[m.group(2)]=m.group(1)
            if rows!=CORE or any(out.iterdir()):
                raise ValueError("wrong core manifest or nonfresh stage")
            for name, h in CORE.items():
                extract(z,names[name],out/name,h)
    print(f"Restored exact Stage 5 {mode} input; outer SHA256 {expect}.")

if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1] not in ("generated","core"):
        raise SystemExit("expected generated|core archive.zip private-output-directory")
    restore(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
