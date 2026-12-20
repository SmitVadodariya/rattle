#!/usr/bin/env python3
"""Validate the exact Stage 2 handoff and same-workflow Stage 3 products."""
import hashlib
import importlib.util
from pathlib import Path
import re
import shutil
import sys
import zipfile

sys.dont_write_bytecode = True
COMPILER = "3afba12bb911d5190573d1c0f68495464d0339aaf7f8f4f2093ca90cd20c286c"
IMAGE = "9980da911864f150123f594c692a61f4950289f77c9c538c1fda1681ffd30e01"
COMPILER_ZIP = "f4672e05e6584769203e8f6ef802dc3880bfb4d09f00774cae961b8879928dce"
GENERATED_ZIP = "66d055ee38e42732e5445887a08f53bea3c25ae77ebf3b120723fbe7da04c0c5"
STAGE2 = {
    "rattle-stage2": ("build/stage2/rattle", COMPILER),
    "antt-musl-image": ("build/cargo/x86_64-unknown-linux-musl/release/image", IMAGE),
}
GENERATED = {
    "compiler/backend/abi/tables/listings/src/lib.rt": "2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5",
    "compiler/proving/logic-hashes/src/lib.rt": "180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61",
    "compiler/cli/source-hash/src/lib.rt": "0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2",
}
TRANSPORT = Path(__file__).resolve().with_name("stage-two-checkpoint.py")

def module():
    spec = importlib.util.spec_from_file_location("existing_transport", TRANSPORT)
    require(spec and spec.loader, "cannot load checked transport")
    out = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(out)
    out.NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]*\.(?:interface|codegen-interface|bodies|object)\Z")
    return out

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def paths(z, allowed):
    actual = z.namelist()
    require(len(actual) == len(allowed) and set(actual) == set(allowed), "unexpected members or duplicate member")

def check(path, expected, limit):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit, "invalid artifact transport")
    require(sha(path) == expected, f"wrong immutable artifact digest: {path.name}")

def extract(z, name, dest, digest, limit):
    info = z.getinfo(name)
    require(0 < info.file_size <= limit, f"unexpected artifact member size: {name}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with z.open(info) as data, dest.open("xb") as out:
        shutil.copyfileobj(data, out, 1024 * 1024)
    require(sha(dest) == digest, f"wrong individual artifact hash: {name}")
    print(f"Validated input {name}: {digest}")

def restore_inputs(root, compiler_artifact, generated_artifact):
    check(compiler_artifact, COMPILER_ZIP, 128*1024**2)
    check(generated_artifact, GENERATED_ZIP, 64*1024**2)
    with zipfile.ZipFile(compiler_artifact) as z:
        paths(z, [*STAGE2, "stage2-sha256.txt"])
        manifest = z.getinfo("stage2-sha256.txt")
        expected = f"{COMPILER}  rattle-stage2\n{IMAGE}  antt-musl-image\n".encode("ascii")
        require(manifest.file_size == len(expected) and z.read(manifest) == expected,
                "Stage 2 manifest does not match the published receipt")
        for name, (dest, digest) in STAGE2.items():
            extract(z, name, root/dest, digest, 128*1024**2)
    with zipfile.ZipFile(generated_artifact) as z:
        paths(z, [*GENERATED, "stage1/bootstrap"])
        for name, digest in GENERATED.items():
            extract(z, name, root/"build"/name, digest, 16*1024**2)
    print("Independent consumer verified Stage 2 archive, manifest, compiler, image and three generated sources. No Stage 1 compiler or interfaces restored.")

if __name__ == "__main__":
    action,*args = sys.argv[1:]
    if action == "restore-inputs":
        restore_inputs(*map(Path, args))
    elif action == "pack":
        module().pack(Path(args[0]), Path(args[1]), args[2], args[3:])
    elif action == "restore":
        module().restore(Path(args[0]), Path(args[1]), args[2], args[3], args[4:])
    else:
        raise SystemExit("expected restore-inputs, pack or restore")
