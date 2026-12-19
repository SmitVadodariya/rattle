"""Compare conditional relay outcomes with independent herd7 models.
Run from the repository root with the herd7 binary and its model directory.
"""
import itertools
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

oracle = runpy.run_path(str(Path(__file__).with_name("051-relay-model.py")))["outcomes"]
models = {"C": "c11_partialSC.cat", "AArch64": "aarch64.cat", "RISCV": "riscv.cat"}


def litmus(arch, bits, value, split=False):
    w, r, rmw = map(int, bits)
    if split and rmw:
        raise ValueError("RMW must read and write the same flag")
    name = ("Split" if split else "") + f"Relay{arch}{bits}V{value}"
    if arch == "C":
        update = ("int b = atomic_fetch_add_explicit(y,1,memory_order_relaxed);"
                  if rmw else "atomic_store_explicit(y,2,memory_order_relaxed);")
        init = f"""C {name}
{{}}
P0(atomic_int *x, atomic_int *y) {{
  atomic_store_explicit(x,1,memory_order_relaxed);
  atomic_store_explicit(y,1,memory_order_{'release' if w else 'relaxed'});
}}
P1(atomic_int *y) {{
  int a = atomic_load_explicit(y,memory_order_relaxed);
  {update}
}}
P2(atomic_int *x, atomic_int *y) {{
  int c = atomic_load_explicit(y,memory_order_{'acquire' if r else 'relaxed'});
  int d = atomic_load_explicit(x,memory_order_relaxed);
}}"""
        if split:
            init = (init.replace("P1(atomic_int *y)", "P1(atomic_int *y, atomic_int *z)")
                    .replace("store_explicit(y,2", "store_explicit(z,2")
                    .replace("P2(atomic_int *x, atomic_int *y)", "P2(atomic_int *x, atomic_int *z)")
                    .replace("int c = atomic_load_explicit(y,", "int c = atomic_load_explicit(z,"))
        regs = ["a", "b", "c", "d"]
    else:
        if arch == "AArch64":
            loc = "0:X0=x; 0:X1=y; 0:X2=1; 1:X1=y; 1:X2=1; 1:X5=2; 2:X0=x; 2:X1=y;"
            writer = ["STR W2,[X0]", ("STLR" if w else "STR")+" W2,[X1]"]
            relay = ["LDR W3,[X1]", "LDADD W2,W4,[X1]" if rmw else "STR W5,[X1]"]
            reader = [("LDAR" if r else "LDR")+" W3,[X1]", "LDR W4,[X0]"]
            regs = ["X3","X4","X3","X4"]
        else:
            loc = "0:x10=x; 0:x11=y; 0:x12=1; 1:x11=y; 1:x12=1; 1:x15=2; 2:x10=x; 2:x11=y;"
            writer = ["sw x12,0(x10)"] + ["fence rw,w"]*w + ["sw x12,0(x11)"]
            relay = ["lw x13,0(x11)", "amoadd.w x14,x12,(x11)" if rmw else "sw x15,0(x11)"]
            reader = ["lw x13,0(x11)"] + ["fence r,rw"]*r + ["lw x14,0(x10)"]
            regs = ["x13","x14","x13","x14"]
        if split:
            reg = "X1" if arch == "AArch64" else "x11"
            dest = "X6" if arch == "AArch64" else "x16"
            loc = loc.replace("2:"+reg+"=y;", "2:"+reg+"=z; 1:"+dest+"=z;")
            relay[-1] = relay[-1].replace(reg, dest)
        init = f"{arch} {name}\n{{\n{loc}\n}}\nP0 | P1 | P2 ;"
        for row in itertools.zip_longest(writer, relay, reader, fillvalue=""):
            init += "\n" + " | ".join(row) + " ;"
    a,b,c,d = regs
    terms = [f"1:{a}=1"] + [f"1:{b}=1"]*rmw + [f"2:{c}=2", f"2:{d}={value}"]
    return name, init + "\nexists (" + " /\\ ".join(terms) + ")\n"


def possible(output, name):
    rows = [line.split() for line in output.splitlines() if line.startswith("Observation ")]
    if len(rows) != 1 or len(rows[0]) != 5 or rows[0][1] != name:
        raise ValueError("bad observation for "+name)
    _,_,verdict,p,n = rows[0]
    if verdict not in ("Never","Sometimes") or not p.isdecimal() or not n.isdecimal():
        raise ValueError(rows)
    if int(n) < 1 or (verdict == "Sometimes") != (int(p) > 0):
        raise ValueError("inconsistent witnesses")
    if re.search(r"(?im)^(?:Flag|Undefined|Fatal|Warning|Error)",output):
        raise ValueError("unexpected model diagnostic")
    return int(p)>0


def expected_set(arch, bits, split):
    w, r, rmw = (b=="1" for b in bits)
    if arch == "C":
        return sorted(oracle(w, r, rmw))
    # With a single flag, the relay read of 1 orders the two flag writes
    # in coherence. A release and an acquire then close the stale-read
    # cycle even for the ordinary store. Moving it to z removes this edge.
    return [1] if w and r and not split else [0, 1]


def main(exe, lib):
    out = Path("evidence/relay")
    out.mkdir(parents=True,exist_ok=True)
    results = {}
    errors = []
    for arch,cat in models.items():
        cases = [(bits,split) for bits in map("".join,itertools.product("01",repeat=3))
                 for split in (False,True) if not split or bits[-1]=="0"]
        for bits, split in cases:
            label = ("Split" if split else "") + arch
            expected = expected_set(arch,bits,split)
            got = []
            for value in (0,1):
                name, program = litmus(arch,bits,value,split)
                path = out/(name+".litmus")
                path.write_text(program)
                test = subprocess.run([exe,"-I",lib,"-model",cat,str(path)],
                                      text=True,capture_output=True,timeout=30)
                (out/(name+".txt")).write_text(test.stdout+test.stderr)
                try:
                    if test.returncode or test.stderr.strip():
                        raise ValueError(test.stderr[:400])
                    if possible(test.stdout,name):
                        got.append(value)
                    altered = test.stdout.replace("Sometimes","Never") if "Sometimes" in test.stdout else test.stdout.replace("Never","Sometimes")
                    try:
                        possible(altered,name)
                    except ValueError:
                        pass
                    else:
                        raise ValueError("inverted verdict survived")
                except ValueError as exc:
                    print(name,exc,test.stdout[-300:],flush=True)
                    errors.append(name)
            results[label+bits] = got
            if got != expected:
                errors.append((label,bits,got,expected))
            print(label,bits,got,expected,flush=True)
    (out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    if errors:
        raise SystemExit(str(errors))
    print("36 conditional sets matched, 72 queries and 72 inverted controls checked")


if __name__ == "__main__":
    main(*sys.argv[1:])
