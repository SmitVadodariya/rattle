#!/usr/bin/env python3
from itertools import product

def result(first, second):
    # Algebraically reduce the fixed case effects; do not implement the loop again.
    return ((first ^ second) % (1 << 31)) ^ (2 ^ 3 ^ 4)

edge=(0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff)
for a,b in product(edge,repeat=2):
    print(result(a,b))
s=39
for _ in range(4096):
    a=(s*1664525+1013904223) %(2**32)
    s=(a*1664525+1013904223) %(2**32)
    print(result(a,s))
