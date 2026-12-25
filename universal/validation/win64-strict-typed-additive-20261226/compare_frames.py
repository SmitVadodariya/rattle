"""Verify original Judge corpus frame I/O across two unaltered GitHub ZIPs.
Usage: python3 compare_frames.py FIRST.zip SECOND.zip
The two selected cases use unbounded-normal and typed-rejection replies only.
Protocol: antt/kernels/judge/src/door.rs, Hand::answer and put().
"""
import json
import sys
import zipfile

def decode(data):
    tag = data[0]
    if tag not in (0, 1, 2):
        raise ValueError(f"unexpected frame tag {tag}; refusing to ignore it")
    head = 2 + data[1] if tag == 2 else 1
    if head > len(data):
        raise ValueError("short verdict")
    pos, costs = head, []
    for _ in range(4):
        value, shift = 0, 0
        while True:
            k = data[pos]
            pos += 1
            value |= (k & 127) << shift
            if k < 128:
                break
            shift += 7
            if shift >= 70:
                raise ValueError("oversized cost")
        costs.append(value)
    return data[:head], costs, data[pos:]

def verify(first, second):
    stats = {}
    with zipfile.ZipFile(first) as a, zipfile.ZipFile(second) as b:
        names = lambda z: {n for n in z.namelist() if n.startswith("case-") and n.endswith((".in", ".open", ".out", ".antt"))}
        if names(a) != names(b):
            raise ValueError("fixture/frame inventory mismatch")
        for n in sorted(names(a)):
            x,y = a.read(n), b.read(n)
            if not n.endswith(".out"):
                if x != y:
                    raise ValueError(f"request, open receipt or fixture mismatch: {n}")
                continue
            case = n.split("/")[0]
            row = stats.setdefault(case, {"matched_observations": 0, "byte_identical_replies": 0, "cost_only_differences": []})
            a0, ac, ar = decode(x)
            b0, bc, br = decode(y)
            if a0!=b0 or ar!=br:
                raise ValueError(f"verdict (including reason) or dependency bytes differ: {n}")
            row["matched_observations"] += 1
            if x == y:
                row["byte_identical_replies"] += 1
            else:
                if ac == bc:
                    raise ValueError(f"unexpected noncanonical encoding: {n}")
                row["cost_only_differences"].append({"frame": n, "first": ac, "second": bc})
    if {k:v["matched_observations"] for k,v in stats.items()}!={"case-0":15, "case-1":93}:
        raise ValueError("unexpected frame counts")
    return stats

if __name__ == "__main__":
    print(json.dumps(verify(*sys.argv[1:]), indent=2))
