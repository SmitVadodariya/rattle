#!/usr/bin/env python3
from itertools import product

def word(a,b):
    return ((a+b)*b) % (2**32)

edges=(0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff)
for a,b in product(edges,repeat=2):
    print(word(a,b))
state=39
for _ in range(65536):
    a=(1664525*state+1013904223)%(2**32)
    state=(1664525*a+1013904223)%(2**32)
    print(word(a,state))
