#!/usr/bin/env python3
"""Read the accepted Stage 3 inputs and lowered bodies from one exact producer."""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import zipfile

sys.dont_write_bytecode = True
PRODUCER_RUN = "50557296684"
PRODUCER_COMMIT = "c0ada5e1339318d50139a175193d14a516fb629c"
INPUT_ZIP = "963b966a5279b67b05f457b3c5b65f229081aeb0726dd51a232c467117237b18"
BODY_ZIP = "33724b179d529072dc9f2f973da3ad096de873b07d80e461a9be11bfb1a9a920"

def load_known():
    path = Path(__file__).resolve().with_name("stage-three-transport.py")
    spec = importlib.util.spec_from_file_location("checked_input", path)
    if not spec or not spec.loader:
        raise ValueError("cannot load audited transport")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def prepare(root, input_outer, body_outer, transfer):
    m = load_known()
    m.check(input_outer, INPUT_ZIP, 128*1024**2)
    m.check(body_outer, BODY_ZIP, 128*1024**2)
    with zipfile.ZipFile(input_outer) as z:
        expected = {p.removeprefix("build/"):(p,d) for p,d in m.STAGE2.values()}
        expected.update({p:("build/"+p,d) for p,d in m.GENERATED.items()})
        m.paths(z, expected)
        for name,(dest,digest) in expected.items():
            m.extract(z,name,root/dest,digest,128*1024**2)
    body = transfer/"body-3.zip"
    with zipfile.ZipFile(body_outer) as z:
        m.paths(z, ["body-3.zip"])
        info=z.getinfo("body-3.zip")
        m.require(0 < info.file_size <= 128*1024**2,"invalid inner transport size")
        with z.open(info) as source,body.open("xb") as output:
            shutil.copyfileobj(source,output,1024*1024)
    old = {k:os.environ[k] for k in ("GITHUB_RUN_ID","GITHUB_SHA")}
    os.environ.update(GITHUB_RUN_ID=PRODUCER_RUN,GITHUB_SHA=PRODUCER_COMMIT)
    try:
        with zipfile.ZipFile(body) as z:
            paths=[n for n in z.namelist() if n!="manifest.json"]
            for suffix in (".interface",".codegen-interface",".bodies"):
                m.require(sum(n.endswith(suffix) for n in paths)==209,"wrong exact body checkpoint member count")
            m.require(len(paths)==627,"wrong total checkpoint member count")
            for name,digest in m.module().check(z,"body-3",paths).items():
                with z.open(name) as f:
                    m.require(hashlib.file_digest(f,"sha256").hexdigest()==digest,
                              f"checked body changed: {name}")
    finally:
        os.environ.update(old)
    print("Verified both pinned GitHub artifact ZIPs, five inputs and all 627 lowered products; no body rebuilt.")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a",encoding="ascii") as out:
        out.write(f"body-digest={m.sha(body)}\n")

if __name__=="__main__":
    prepare(*map(Path, sys.argv[1:]))
