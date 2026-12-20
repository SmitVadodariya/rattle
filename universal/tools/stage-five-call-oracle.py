#!/usr/bin/env python3
"""Independent unsigned addition modulo the word width, not the MIR emitter."""
from itertools import product
edge=(0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff)
for a,b in product(edge,repeat=2):
    print((a+b)%(1<<32))
s=39
for _ in range(4096):
    a=(s*1664525+1013904223)%(1<<32)
    s=(a*1664525+1013904223)%(1<<32)
    print((a+s)%(1<<32))
