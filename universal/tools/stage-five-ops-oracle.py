#!/usr/bin/env python3
"""Exact independent outputs, using unbounded Python integers and modulo 2**32."""
from itertools import product

def pairs():
    edge=(0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff)
    yield from product(edge,repeat=2)
    s=39
    for _ in range(4096):
        a=(s*1664525+1013904223) % (1<<32)
        s=(a*1664525+1013904223) % (1<<32)
        yield a,s

for a,b in pairs():
    words=((a+b)%(1<<32),(a-b)%(1<<32),(a*b)%(1<<32),a&b,a,0x80000001,(a^0xa5a5a5a5)&b)
    print(*words,sep=",")
