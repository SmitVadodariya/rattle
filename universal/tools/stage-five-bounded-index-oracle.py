#!/usr/bin/env python3
from itertools import product
bias=[0x10203040,0x11335577,0x77aa55cc,0x01234567,0x55667700,0xa5a5a5a5,0xe6e6ccbb]
def check(index,seed):
    if index>=len(bias): return 2**32-1
    return (seed^bias[index])%(2**31)
edge=(0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff)
indexes=(0,1,2,3,4,5,6,7,8,255,2147483647,2147483648,4294967295)
for a,b in product(indexes,edge): print(check(a,b))
s=39
for i in range(4096):
    s=(s*1664525+1013904223)%2**32
    a=s if i%2 else (s>>4)%10
    s=(s*1664525+1013904223)%2**32
    print(check(a,s))
