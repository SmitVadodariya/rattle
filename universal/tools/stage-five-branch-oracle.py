#!/usr/bin/env python3
"""Oracle for only the two C1 branch outcomes."""
from itertools import product
edge=(0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff)
for a,b in product(edge,repeat=2):
    print(2779096485 if a==b else 2147483649)
state=39
for i in range(4096):
    a=(1664525*state+1013904223)%(1<<32)
    state=(1664525*a+1013904223)%(1<<32)
    b=a if i%2==0 else state
    print(2779096485 if a==b else 2147483649)
