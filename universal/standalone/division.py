"""Generate independent quotients via magnitudes. Check whole output streams."""
from hashlib import sha256
from pathlib import Path
from struct import pack
from itertools import product
import sys

def evaluate(a,b,f):
    bits = 64 if f&1 else 32
    mod = 1 << bits
    sign = bool(f&2)
    mode = f>>3
    def number(x):
        x %= mod
        return x-mod if sign and x >= mod//2 else x
    a,b = number(a),number(b)
    if not b or mode == 3:
        return 0,0
    q = abs(a)//abs(b)
    if (a<0)!=(b<0):
        q = -q
    r = a-q*b
    if abs(r)>=abs(b) or (r and (r<0)!=(a<0)):
        raise ValueError("remainder")
    maximum = mod//2-1 if sign else mod-1
    if q > maximum:
        if not mode:
            return 0,0
        if mode == 2:
            q = maximum
    return 1,(r if f&4 else q)%mod

def pairs():
    seed = 0x531
    def fresh():
        nonlocal seed
        seed=(6364136223846793005*seed+1442695040888963407)%(1<<64)
        return seed
    for f in range(32):
        m=1<<(64 if f&1 else 32)
        edge=[0,1,2,3,m//2-1,m//2,m//2+1,m-3,m-2,m-1]
        for a,b in product(edge,repeat=2):
            yield a,b,f
        for _ in range(2048):
            yield fresh(),fresh(),f

def check(data,expected):
    if data!=expected:
        offset=next((i for i,(a,b) in enumerate(zip(data,expected)) if a!=b),min(len(data),len(expected)))
        raise ValueError(f"record {offset//16}, byte {offset%16}")

def main():
    src=Path("rattle/logic/semantics/language/src/Operators.antt").read_bytes()
    if sha256(src).hexdigest()!="36e278af4b7dbe282fa6d891505aa9603c00d98891c8daa276262ca1471309bb":
        raise ValueError("review operator semantics")
    rows=list(pairs())
    inputs=b"".join(pack("<QQQ",*row) for row in rows)
    results=[evaluate(*row) for row in rows]
    expected=b"".join(pack("<QQ",*row) for row in results)
    if len(sys.argv)==1:
        Path("pairs.bin").write_bytes(inputs)
        Path("expected.bin").write_bytes(expected)
    else:
        check(Path("pairs.bin").read_bytes(),inputs)
        for file in sys.argv[1:]:
            check(Path(file).read_bytes(),expected)
            print(file,"matched",sha256(expected).hexdigest())
    for index in [0,1,2,3,6,7,10,11,18,19,22,23,24]:
        m=1<<(64 if index&1 else 32)
        pos=rows.index((m//2,m-1 if index&2 else 0,index))
        bad=bytearray(expected)
        bad[16*pos+(8 if results[pos][0] else 0)] ^= 1
        try:
            check(bad,expected)
        except ValueError:
            continue
        raise ValueError("undetected mutation")
    print(len(rows),"cases",sum(x[0] for x in results),"defined, 13 corruptions rejected")

if __name__=="__main__":
    main()
