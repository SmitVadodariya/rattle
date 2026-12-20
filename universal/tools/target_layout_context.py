#!/usr/bin/env python3
"""Opt-in Rattle layout intake; native backend/proof/cache are untouched."""
import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path

WITNESS_SHA="45eae0699f09958c82528aa9d088e83f219d8804757e8e0c1206b8ffae3d3203"
AUTHORITY="authority=rattle-layout-engine\ttarget=x86_64-linux\tentry=scalar040::main"
CORE_SCOPE="rattle-stage5-040-k1-closed-scalars-array-v1"
NATIVE_TYPES=("[u32;7]","IntoIter<u32,7>","Option<u32>","Window<u32,7>","[Slot<u32>;7]","Slot<u32>","usize","NonNull")
WASM_ALLOWED=("[u32;7]","usize","NonNull")

def fail(check, message):
    if not check:raise ValueError(message)

def encode(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")

def digest(data):
    return hashlib.sha256(data).hexdigest()

@dataclass(frozen=True)
class Target:
    name:str
    pointer_bytes:int
    pointer_align:int
    usize_bytes:int
    usize_align:int
    int32_size:int
    int32_align:int
    endian:str
    scope:str

# Not an exposed ABI or Target for arbitrary MIR. Only the listed widths and
# alignments are admitted. An independent executed Clang probe validates each.
X64=Target("x86_64-linux",8,8,8,8,4,4,"little","existing-exact-stage5-witness")
WASM=Target("wasm32-private",4,4,4,4,4,4,"little","closed-scalars-and-u32-array")
PROFILES={p.name:p for p in (X64,WASM)}

def parse_native(raw):
    fail(type(raw) is bytes and len(raw)<8192 and digest(raw)==WITNESS_SHA,"not the exact J1 native layout witness")
    rows=raw.decode("ascii").splitlines()
    fail(rows[0]==AUTHORITY and rows.count(AUTHORITY)==1,"native layout provenance mismatch")
    layouts={}
    for line in rows[1:]:
        m=re.fullmatch(r"layout=([^\t]+)\tsize=(\d+)\talign=(\d+)\tniche_size=(\d+)\tniche_count=(\d+)",line)
        if m:
            name=m[1]
            fail(name not in layouts,"repeated native layout")
            layouts[name]={"size":int(m[2]),"align":int(m[3]),"evidence":[]}
        else:
            key=line.split("\t",1)[0].partition("=")[2]
            fail(key in layouts,"out-of-order native layout member")
        layouts[m[1] if m else key]["evidence"].append(line)
    fail(tuple(layouts)==NATIVE_TYPES,"expected exactly eight original x64 geometry records")
    return layouts

class LayoutContext:
    def __init__(self, original, cache_root, target="x86_64-linux"):
        fail(target in PROFILES,"unknown layout target; default native context is unchanged")
        self.profile=PROFILES[target]
        self.native=parse_native(original)
        self.original=original
        self.identity={"target":asdict(self.profile),"scope":CORE_SCOPE,"native_witness_sha256":WITNESS_SHA}
        self.namespace=digest(encode(self.identity))
        self.directory=Path(cache_root)/self.namespace
        self.directory.mkdir(mode=0o700,parents=True,exist_ok=True)
        fail(not self.directory.is_symlink(),"refusing redirected context directory")
        self.hit_count=0
        self.miss_count=0

    @property
    def names(self):
        return NATIVE_TYPES if self.profile==X64 else WASM_ALLOWED

    def compute(self, name):
        fail(name in self.names,"layout outside the closed target scope")
        if self.profile==X64:
            return self.native[name]
        p=self.profile
        fail(p.endian=="little","mismatched scalar endian contract")
        if name=="usize":
            return {"size":p.usize_bytes,"align":p.usize_align,"non_null_semantics":"not applicable"}
        if name=="NonNull":
            return {"size":p.pointer_bytes,"align":p.pointer_align,"non_null_semantics":"not established"}
        fail(name=="[u32;7]" and p.int32_size%p.int32_align==0,"unverified array stride")
        offsets=list(range(0,7*p.int32_size,p.int32_size))
        fail(all(o%p.int32_align==0 and o+p.int32_size<=7*p.int32_size for o in offsets),"out-of-bounds or unaligned array geometry")
        return {"size":7*p.int32_size,"align":p.int32_align,"stride":p.int32_size,"offsets":offsets}

    def path(self, name):
        fail(name in self.names,"layout outside the closed target scope")
        return self.directory/(digest(encode({"name":name,"namespace":self.namespace}))+".json")

    def layout(self, name):
        out=self.compute(name)
        raw=encode({"authority":self.identity,"namespace":self.namespace,"type":name,"layout":out})
        path=self.path(name)
        if path.exists() or path.is_symlink():
            fail(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<8192,
                 "invalid cache file")
            # The replay cache is not an authority. Even a same-name/same-target
            # record with forged contents must agree with checked geometry.
            fail(path.read_bytes()==raw,"cache evidence or target does not match checked layout")
            self.hit_count+=1
        else:
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,"wb") as f:f.write(raw)
            self.miss_count+=1
        return out

    def replay_default_native(self):
        fail(self.profile==X64,"cannot replay an x64 layout as another target")
        return (AUTHORITY+"\n"+"\n".join(l for k in self.names for l in self.layout(k)["evidence"])+"\n").encode("ascii")
