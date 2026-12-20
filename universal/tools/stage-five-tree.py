#!/usr/bin/env python3
"""Reconstitute the two upstream stage directories only from separately verified outputs."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

def ensure(ok, message):
    if not ok:
        raise ValueError(message)

def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src,"sha256").hexdigest()

def extract_plain(src, member, target, limit):
    info=src.getinfo(member)
    ensure(not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16) and 0<info.file_size<=limit, "unexpected artifact entry")
    with src.open(info) as f, target.open("xb") as out:
        shutil.copyfileobj(f,out,1024*1024)
    ensure(target.stat().st_size==info.file_size,"truncated member")

def put(source, root, name):
    ensure(source.is_file() and not source.is_symlink() and source.stat().st_nlink==1 and source.stat().st_size>0, "not plain: "+name)
    with source.open("rb") as src,(root/name).open("xb") as dest:
        shutil.copyfileobj(src,dest,1024*1024)

def main():
    stage, anchor, temp, receipt = map(Path,sys.argv[1:5])
    objs=sys.argv[5:]
    ensure(len(objs)==209 and len(set(objs))==209 and objs[0]=="core.object" and all(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_-]*\.object',s) for s in objs), "invalid crate objects")
    tools=Path(__file__).resolve().parent
    transport=str(tools/"stage-three-transport.py")
    bodies=[obj.removesuffix(".object")+"."+suffix for obj in objs for suffix in ("bodies","interface","codegen-interface")]
    expected=set(bodies+objs+["rattle"])
    ensure(len(expected)==837, "incomplete upstream inventory")
    work=Path(tempfile.mkdtemp(prefix="stage5-equality.",dir=temp))
    old=work/"stage4"; new=work/"stage5"; old.mkdir(); new.mkdir()
    env4=dict(os.environ,STAGE4_BODY_RUN="50600051245",STAGE4_BODY_COMMIT="4e827ea605b899e395b3c0defc0ac006dd9f0398",STAGE4_BODY_OUTER="9aa1f485bcde35c70a3c15f2fe4bd6e594f4992421d54e0505cee29c5302dc07",STAGE4_BODY_INNER="7c7b5519b74704a0cc64ad1b88fab03dc476b6ce88a4d373c15eb9cbc6f14067",STAGE4_BODY_BYTES="40881133")
    subprocess.run([sys.executable,str(tools/"stage-four-previous.py"),str(temp/"stage4-bodies-ref.zip"),str(work/"b4.zip"),str(old),transport,*bodies],check=True,env=env4)
    subprocess.run([sys.executable,str(tools/"stage-five-previous.py"),str(temp/"stage5-bodies.zip"),str(work/"b5.zip"),str(new),transport,*bodies],check=True)
    old_core=work/"old-core";old_core.mkdir()
    subprocess.run([sys.executable,str(tools/"stage-four-inputs.py"),"core",str(temp/"stage4-core-ref.zip"),str(old_core)],check=True)
    put(old_core/"core.object",old,"core.object")
    rows=[line.split("\t") for line in (tools/"stage-five-reference-shards.tsv").read_text().splitlines()]
    ensure(len(rows)==20, "missing original shards")
    for ix,(idx,art,size,d) in enumerate(rows,1):
        ensure(int(idx)==ix and art.isdecimal() and size.isdecimal() and re.fullmatch(r'[0-9a-f]{64}',d), "invalid reference shard record")
        label=f"opt-{ix}"
        outer=temp/f"reference-{ix}.zip"
        ensure(outer.is_file() and not outer.is_symlink() and outer.stat().st_size==int(size) and digest(outer)==d, "wrong original artifact")
        with zipfile.ZipFile(outer) as z:
            names=z.namelist()
            ensure(len(names)==2 and set(names)=={label+".sha256",label+".zip"},"unexpected outer shard membership")
            ensure(z.getinfo(label+".sha256").file_size==65, "invalid inner digest size")
            pin=z.read(label+".sha256").decode("ascii")
            ensure(re.fullmatch("[0-9a-f]{64}\\n",pin),"bad inner shard pin")
            inner=work/(label+".zip"); extract_plain(z,label+".zip",inner,256*1024**2)
        target=work/label;target.mkdir()
        names=objs[1+(ix-1)*208//20:1+ix*208//20]
        subprocess.run([sys.executable,transport,"restore",str(target),str(inner),label,pin.strip(),*names],check=True,
                       env=dict(os.environ,GITHUB_RUN_ID="50600474425",GITHUB_SHA="d90e8694c400697859a647a7ab96c1c94b5af05d"))
        for name in names: put(target/name,old,name)
    for name in objs: put(stage/name,new,name)
    put(anchor/"rattle-stage4",old,"rattle"); put(stage/"rattle.link",new,"rattle")
    for folder in (old,new):
        ensure({p.name for p in folder.iterdir()}==expected,"unexpected upstream tree membership")
    # The wrapper performs the same recursive byte check as the pinned upstream bootstrap.
    subprocess.run(["diff","--recursive","--brief",str(old),str(new)],check=True)
    with (receipt/"fixed-point-tree.sha256").open("x") as out:
        for name in sorted(expected): out.write(digest(new/name)+"  "+name+"\n")
    print("Exact recursive Stage 4/5 product-tree comparison: 837/837 identical (627 front-end, 209 O3 objects, 1 compiler ELF).")
    print("This is byte reproducibility on the pinned bootstrap, not a theorem or a general correctness proof.")
if __name__=="__main__":
    main()
