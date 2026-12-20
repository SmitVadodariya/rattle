#!/usr/bin/env python3
"""Independent reference for the C2 branch-merge, unsigned arithmetic."""
from itertools import product
edge=(0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff)
def answer(a,b):
    # Modulo expresses the low 31 bits without sharing the fixture's bit-mask syntax.
    low = a % (1<<31) if a==b else b % (1<<31)
    return ((low ^ 1) + (1<<31) if a==b else low) ^ 0x13579bdf
for a,b in product(edge,repeat=2):
    print(answer(a,b))
s=39
for i in range(4096):
    a=(s*1664525+1013904223) % (1<<32)
    s=(a*1664525+1013904223) % (1<<32)
    print(answer(a,a if i%2==0 else s))
