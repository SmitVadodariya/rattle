"""Recheck the pinned 059 ZIP without executing binaries. Uses integer identities."""
import hashlib
import io
from pathlib import Path
import struct
import sys
import zipfile


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate(rows, stream):
    require(len(stream)==16*len(rows), "length")
    counts = [0]*32
    for (x,y,f),(present,raw) in zip(rows,struct.iter_unpack("<QQ",stream)):
        require(f<32,"flags")
        counts[f]+=1
        width=64 if f&1 else 32
        mod=1<<width
        signed=bool(f&2)
        def decode(v):
            v &= mod-1
            return v-mod if signed and v>=mod//2 else v
        a,b,result=map(decode,(x,y,raw))
        mode=f>>3
        overflow = signed and a == -(mod//2) and b == -1
        if mode==3 or not b or (mode==0 and overflow):
            require((present,raw)==(0,0),"undefined")
            continue
        require(present==1 and raw<mod,"representation")
        if overflow:
            require(result==(0 if f&4 else a if mode==1 else -a-1),"overflow")
            continue
        if f&4:
            remainder=result
            require((a-result)%b==0,"congruence")
        else:
            remainder=a-result*b
        require(abs(remainder)<abs(b) and remainder*a>=0,"remainder sign or magnitude")
    require(counts==[2148]*32,"coverage")


def verify(path):
    data=path.read_bytes()
    require(digest(data)=="7f5534b14c7ea3e7de84bd486f489ca3e58cd98d83b8edb10f614dc492122245","archive")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files={k:z.read(k) for k in z.namelist()}
        require(len(files)==len(z.namelist())==16,"members")
    sums=files.pop("SHA256SUMS").decode().splitlines()
    require(sorted(sums)==sorted(digest(v)+"  "+k for k,v in files.items()),"checksums")
    require(files["revision"].decode().strip()=="94f7b797a8084ec3981fefcf7e24529551107c85","revision")
    rows=list(struct.iter_unpack("<QQQ",files["pairs.bin"]))
    for name in ["host","wasm","aarch64","riscv64","expected"]:
        validate(rows,files[name+".bin"])
    orig=files["expected.bin"]
    for f in range(32):
        bad=bytearray(orig)
        # Touch the overflow edge or the defined 1/2 case in each mode.
        pos=rows.index((1<< (63 if f&1 else 31),(1<<(64 if f&1 else 32))-1,f)) if f&2 else rows.index((1,2,f))
        bad[pos*16+(8 if bad[pos*16] else 0)] ^= 1
        try:
            validate(rows,bad)
        except ValueError:
            continue
        raise ValueError(f"mutation survived at {f}")
    print("059 ZIP verified by identities, 5 streams, 32 flag groups, 32 mutations rejected")


if __name__=="__main__":
    verify(Path(sys.argv[1]))
