#!/usr/bin/env python3
"""Strict cross-workflow reader: only complete Stage 5 body products."""
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import stat
import sys
import zipfile

def main(outer, inner, out, transport_script, names):
    pins = {k:os.environ[k] for k in (
        "STAGE5_BODY_RUN", "STAGE5_BODY_COMMIT", "STAGE5_BODY_OUTER",
        "STAGE5_BODY_INNER", "STAGE5_BODY_BYTES",
    )}
    for key, pattern in (("STAGE5_BODY_RUN",r"[1-9][0-9]*"),("STAGE5_BODY_COMMIT",r"[0-9a-f]{40}"),
                         ("STAGE5_BODY_OUTER",r"[0-9a-f]{64}"),("STAGE5_BODY_INNER",r"[0-9a-f]{64}"),
                         ("STAGE5_BODY_BYTES",r"[1-9][0-9]{0,8}")):
        if not re.fullmatch(pattern,pins[key]):
            raise ValueError("unverified source pin")
    if len(names)!=627 or len(set(names))!=627:
        raise ValueError("the pinned body graph must have 627 unique products")
    if not outer.is_file() or outer.is_symlink() or outer.stat().st_size!=int(pins["STAGE5_BODY_BYTES"]):
        raise ValueError("unexpected transport length or shape")
    with outer.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=pins["STAGE5_BODY_OUTER"]:
            raise ValueError("wrong exact body outer archive")
    with zipfile.ZipFile(outer) as z:
        if z.namelist()!=["stage5-body-3.zip"]:
            raise ValueError("unexpected outer wrapper members")
        m=z.getinfo("stage5-body-3.zip")
        if not 0<m.file_size<=512*1024**2 or stat.S_ISLNK(m.external_attr>>16):
            raise ValueError("wrong inner archive shape")
        got=0
        h=hashlib.sha256()
        with z.open(m) as f,inner.open("xb") as sink:
            while block:=f.read(1024**2):
                got+=len(block)
                if got>m.file_size:
                    raise ValueError("inner archive expansion limit")
                h.update(block)
                sink.write(block)
        if got!=m.file_size or h.hexdigest()!=pins["STAGE5_BODY_INNER"]:
            raise ValueError("wrong sealed body prefix digest")
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location("checked_transport",transport_script)
    if not spec or not spec.loader:
        raise ValueError("could not load the pinned transport reader")
    wrapper=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wrapper)
    os.environ["GITHUB_RUN_ID"]=pins["STAGE5_BODY_RUN"]
    os.environ["GITHUB_SHA"]=pins["STAGE5_BODY_COMMIT"]
    wrapper.module().restore(out,inner,"stage5-body-3",pins["STAGE5_BODY_INNER"],names)

if __name__=="__main__":
    if len(sys.argv)<6:
        raise SystemExit("expected outer inner output checked-transport.py names…")
    main(*map(Path,sys.argv[1:5]),sys.argv[5:])
