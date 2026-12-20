#!/usr/bin/env python3
"""Pure indexed reference for selected and following consumption outcomes."""
state=39
for _ in range(64):
    values=[]
    for i in range(7):
        state=(state*1664525+1013904223)%2**32
        values.append(state%2**31)
    outcomes=values+[2**32-1]*3
    for k in range(8):
        print(*outcomes[k:k+3],sep="\n")
