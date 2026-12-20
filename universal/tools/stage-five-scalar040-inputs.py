#!/usr/bin/env python3
"""Install only allowlisted artifacts from the exact public Stage 5 checkpoint."""
import hashlib
from pathlib import Path
import re
import stat
import sys
import zipfile

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def ensure(ok, why):
    if not ok:
        raise ValueError(why)

def extract(z, name, dst, count):
    i=z.getinfo(name)
    ensure(i.file_size==count and not i.is_dir() and not stat.S_ISLNK(i.external_attr>>16), "Unexpected member shape: "+name)
    h=hashlib.sha256()
    cursor=0
    with z.open(i) as f,dst.open("xb") as out:
        while block:=f.read(1024*1024):
            cursor+=len(block)
            ensure(cursor<=count, "Zip length over the exact limit")
            h.update(block);out.write(block)
    ensure(cursor==count, "Invalid extracted file length")
    return h.hexdigest()

def exact(path, count, digest):
    ensure(path.is_file() and not path.is_symlink() and path.stat().st_size==count and sha(path)==digest, "Incorrect transport: "+path.name)

def main():
    mode,src,dst=sys.argv[1:]
    path=Path(src);out=Path(dst)
    ensure(out.is_dir() and not out.is_symlink() and not any(out.iterdir()), "Nonfresh extraction path")
    if mode=="binary":
        exact(path,72076171,"296aadda92b9371d75bcb51f642f4d8d1b000f59680c35b117fb8852aeb4c497")
        with zipfile.ZipFile(path) as z:
            members={"rattle-stage5","antt-musl-image","stage5-sha256.txt","link-inputs.sha256","fixed-point-tree.sha256","functional/results.tsv"}
            members.update(f"functional/{p}.{e}" for p in ("alias","unit") for e in ("elf","stdout","stderr"))
            ensure(len(z.namelist())==len(members) and set(z.namelist())==members,"Unexpected outer contents")
            binary=out/"rattle-stage5"
            ensure(extract(z,"rattle-stage5",binary,111869920)=="f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0","Incorrect compiler bytes")
            binary.chmod(0o555)
            m=z.getinfo("fixed-point-tree.sha256")
            ensure(0<m.file_size<131072, "Unexpected digest inventory size")
            data=z.read(m)
            ensure(hashlib.sha256(data).hexdigest()=="95ba42e859cc4e83a1ec6f7f1cc87af7afaa302e04b66a37747d6e8551f241f4" and len(data.splitlines())==837,"Invalid fixed-point inventory")
            (out/"product-tree.sha256").write_bytes(data)
    elif mode=="objects":
        exact(path,3024685,"4721919f5f337553eba1b86d602218de514487bd14fc309474c916874d1d0c81")
        with zipfile.ZipFile(path) as z:
            ensure(len(z.namelist())==2 and set(z.namelist())=={"opt-1.zip","opt-1.sha256"},"Unexpected shard layout")
            ensure(z.getinfo("opt-1.sha256").file_size==65,"Invalid digest length")
            pin=z.read("opt-1.sha256").decode("ascii")
            ensure(re.fullmatch(r"[a-f0-9]{64}\n",pin), "Invalid inner pin")
            length=z.getinfo("opt-1.zip").file_size
            ensure(0<length<8*1024**2,"Invalid shard size")
            ensure(extract(z,"opt-1.zip",out/"opt-1.zip",length)==pin.strip(),"Incorrect inner shard")
            (out/"opt-1.sha256").write_text(pin,encoding="ascii")
    else:
        raise ValueError("Unapproved input kind")
    print(f"Verified exact {mode} from {path.name}")
if __name__=="__main__":
    main()
