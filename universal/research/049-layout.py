"""Compare a transcription of core/src/alloc/layout.rt with unbounded arithmetic."""
import hashlib
from pathlib import Path

source = Path(__file__).resolve().parents[2] / "rattle/library/core/src/alloc/layout.rt"
if not source.is_file():
    raise FileNotFoundError("Missing Rattle layout source: " + str(source))
if hashlib.sha256(source.read_bytes()).hexdigest() != "18d9d3b84b2badf9ba7cde77ceabb8d19d31a6d4b214e9c89f722c52bda5d1e8":
    raise ValueError("Review changed Rattle layout source before using this model")

import random
from itertools import product

def check(bits):
    limit = 1 << (bits-1)
    mask = 2*limit-1
    rng = random.Random(49000+bits)
    powers = [1 << i for i in range(bits)]

    def valid(s, a):
        return a != 0 and (a & (a-1)) == 0 and s <= ((limit-a) & mask)

    def pad(s, a):
        return ((s+a-1) & mask) & ~(a-1)

    def exact(s, a):
        return ((s+a-1)//a)*a

    def oracle(s, a):
        return a in powers and exact(s,a) < limit

    def same(label, args, actual, expected):
        if actual != expected:
            raise AssertionError((bits,label,args,actual,expected))

    if bits <= 8:
        cases = list(product(range(mask+1),repeat=2))
    else:
        cases = [(s,a) for a in powers+[0,3,mask] for s in
                 (0,1,limit-1,limit,mask,limit-a-1,limit-a,limit-a+1) if 0<=s<=mask]
        cases += [(rng.getrandbits(bits),rng.choice(powers+[rng.getrandbits(bits)]))
                  for _ in range(20000)]
    good = []
    for s,a in cases:
        same('layout',(s,a),valid(s,a),oracle(s,a))
        if valid(s,a):
            good.append((s,a))
            same('pad',(s,a),pad(s,a),exact(s,a))
    if bits <= 8:
        pairs = product(good,repeat=2)
        repeats = product(good,range(mask+1))
    else:
        edges = [(limit-a,a) for a in powers]+[(0,limit),(1,1),(0,1)]
        pairs = list(product(edges,repeat=2))+[(rng.choice(good),rng.choice(good)) for _ in range(50000)]
        repeats = list(product(edges,[0,1,2,mask]))+[(rng.choice(good),rng.getrandbits(bits)) for _ in range(50000)]
    for n, ((s,a),(t,b)) in enumerate(pairs,1):
        off = pad(s,b)
        ref = exact(s,b)
        size = min(mask,off+t)
        align = max(a,b)
        actual = (size,align,off) if valid(size,align) else None
        expected = (ref+t,align,ref) if oracle(ref+t,align) else None
        same('extend',(s,a,t,b),actual,expected)
    for m, ((s,a),count) in enumerate(repeats,1):
        size = min(mask,s*count)
        same('repeat',(s,a,count),size if valid(size,a) else None,
             s*count if oracle(s*count,a) else None)
    print(bits, 'bits: layouts',len(cases),'pads',len(good),'extensions',n,'repetitions',m)

for width in (4, 6, 8, 32, 64):
    check(width)
