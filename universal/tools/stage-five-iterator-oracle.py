#!/usr/bin/env python3
"""Independent prefix checksum derived as a XOR of rotated contributions."""
M=(1<<32)-1
def rot(v, step):
    scale=2**(step%32)
    return (v*scale&M) | (v*scale>>32)
def expected(items,lim):
    taken=items[:lim]
    n=len(taken)
    x=rot(0x13579bdf,7*n)^n
    for i,element in enumerate(taken):
        x^=rot(element,7*(n-i-1))
    return x
edge=(0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff)
cases=[((edge,edge[::-1],(0xaaaaaaaa,)*7),range(1,9))]
for limit in range(1,9):
    for items in cases[0][0]: print(expected(items,limit))
state=39
for _ in range(64):
    buf=[]
    for _ in range(7):
        state=(state*1664525+1013904223)%2**32
        buf.append(state)
    for limit in range(1,9): print(expected(buf,limit))
