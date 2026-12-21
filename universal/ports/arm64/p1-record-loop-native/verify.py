#!/usr/bin/env python3
"""Verify authentic Stage 5 P1 effects in actual generated AArch64 ELFs."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import platform
import re
import shlex
import subprocess
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=ROOT/"p1-native-evidence"
SOURCE=HERE/"p1-stage5-original.zip"
PRODUCER_SHA="ecba5ca4e7c8b610bd5bed8828f72ee52ec5d2adc766a7480eff6dcdfd72e6a8"
PRODUCTS={
    "compose-fixture.mir":"f9b698c75db4e9e4ab1eb5490d7500fb747f610d0d5dc45fe5069994bdd616f4",
    "compose-fixture.rt":"0742852414f56c264a1cae814403f73c3d1eb727fc6f29d60282c67df08d77cb",
    "compose.mir.txt":"977324cba99f5496b7b6511bd1f29daa43a1b918761c5f11e1dbbbba0a96d67a",
    "expected.txt":"688472f4542d333c577d5221aa5d0ff272ad24a28cb4e1c8384646fe81072985",
}
EDGE=(0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff)
def sha(b):return sha256(b).hexdigest()
def ensure(ok,why):
    if not ok:raise RuntimeError(why)

def run(name,args,code=0,stdin=None):
    args=list(map(str,args))
    base=OUT/"commands"/name
    base.with_suffix(".command").write_text(shlex.join(args)+(f" < {stdin}" if stdin else "")+"\n")
    try:
        s=subprocess.run(args,cwd=ROOT,input=stdin.read_bytes() if stdin else None,capture_output=True,timeout=60)
        status,stdout,stderr=s.returncode,s.stdout,s.stderr
    except subprocess.TimeoutExpired as e:
        status,stdout,stderr=124,e.stdout or b"",(e.stderr or b"")+b"\ncommand timeout\n"
    base.with_suffix(".stdout").write_bytes(stdout)
    base.with_suffix(".stderr").write_bytes(stderr)
    base.with_suffix(".status").write_text(f"{status}\n")
    if status!=code:
        print(stderr.decode(errors="replace"),file=sys.stderr)
        raise RuntimeError(f"{name}: status {status} expected {code}")
    return stdout,stderr

def source_files():
    ensure(SOURCE.stat().st_size==71553 and sha(SOURCE.read_bytes())==PRODUCER_SHA,"original provider archive changed")
    with ZipFile(SOURCE) as z:
        ensure(z.testzip() is None,"corrupt provider archive")
        for n in z.namelist():
            ensure("/" not in n and "\\" not in n and n not in (".",".."),"unsafe archive path")
            (OUT/"input"/n).write_bytes(z.read(n))
    for n,digest in PRODUCTS.items():
        ensure(sha((OUT/"input"/n).read_bytes())==digest,"compiler input digest mismatch: "+n)
    inp=OUT/"input"
    ensure((inp/"native-x64.txt").read_bytes()==(inp/"interpret.stdout").read_bytes()==(inp/"expected.txt").read_bytes(),"original oracle, native, interpreter mismatch")
    ensure((inp/"terminal.tsv").read_bytes()==b"complete\t0\n" and (inp/"interpreter-result.txt").read_bytes()==b"returned 0\n","original producer/interpreter status")
    ensure((inp/"native.stderr").read_bytes()==(inp/"interpret.stderr").read_bytes()==b"","original reference stderr")

def once(text,before,after):
    ensure(text.count(before)==1,"missing unique typed edit "+before)
    return text.replace(before,after,1)

def native_exe(mode,path,geometry,bound,write_field):
    gen=OUT/"generated"
    asm=gen/(mode+".S"); elf=gen/(mode+".elf")
    run("emit-"+mode,[sys.executable,HERE/"emit_p1.py",path,geometry,asm])
    run("link-"+mode,["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-no-pie","-Wl,-z,noexecstack",HERE/"caller.c",asm,"-o",elf])
    h,_=run("header-"+mode,["readelf","-h","-W",elf])
    ensure(b"AArch64" in h and b"EXEC" in h,"not target AArch64 executable")
    dis,_=run("disasm-"+mode,["objdump","-dr","--disassemble=rattle_composed",elf])
    instructions=[]
    for line in dis.splitlines():
        m=re.fullmatch(rb"\s*([0-9a-f]+):\s+[0-9a-f]+\s+([.a-z0-9]+)\s*(.*)",line)
        if m: instructions.append((int(m[1],16),m[2],m[3]))
    ops=[op for _,op,_ in instructions]
    ensure(ops.count(b"str")==3 and ops.count(b"ldr")==4 and ops.count(b"b.eq")==2 and sum(x in ops for x in (b"b.hs",b"b.cs"))==1,"missing real bounded loop, branch or record offsets")
    ensure(not (b"bl" in ops or b"blr" in ops),"unexpected call in the closed function")
    cond=[(a,v) for a,t,v in instructions if t==b"cmp"]
    ensure(len(cond)==3 and re.match(rb"w6,\s*#0x"+f"{bound:x}".encode()+rb"\b",cond[0][1]),"wrong native loop bound")
    ensure([(addr,arg) for addr,op,arg in instructions if op==b"b" and int(arg.split()[0],16)<addr]
           and any(re.search(rb"w6, w6, #0x1\b",arg) for _,op,arg in instructions if op==b"add"),"missing strict loop backedge")
    fields=[arg for _,op,arg in instructions if op==b"str"]
    target=rb"w7, \[sp(?:, #0)?\]" if write_field==0 else rb"w7, \[sp, #4\]"
    ensure(re.fullmatch(target,fields[-1]),"wrong post-loop record field displacement")
    return elf

def corpus():
    pairs=list(product(EDGE,repeat=2))
    s=39
    for _ in range(4096):
        a=(s*1664525+1013904223)%(1<<32)
        s=(a*1664525+1013904223)%(1<<32)
        pairs.append((a,s))
    return pairs

def oracle(pairs,variant):
    # Algebraic reduction independent of machine instructions and compiler IR:
    # default counters XOR to 5 in the original, to 1 at bound 4. The other
    # final record field is unchanged, so the new left/right value is XORed
    # with b for the original/shorter writes, or with a for the moved write.
    suffix=1 if variant=="shorter" else 5
    return "".join(f"{((a^b)%(1<<31))^suffix^(a if variant=='moved' else b)}\n" for a,b in pairs).encode()

def main():
    ensure(platform.system()=="Linux" and platform.machine()=="aarch64","actual native arm64 required")
    for leaf in ["commands","input","generated","oracle"]:
        (OUT/leaf).mkdir(parents=True,exist_ok=True)
    run("host",["uname","-a"])
    run("compiler-version",["gcc","--version"])
    target,_=run("compiler-target",["gcc","-dumpmachine"])
    ensure(target==b"aarch64-linux-gnu\n","unexpected native GNU toolchain")
    head,_=run("revision",["git","rev-parse","HEAD"])
    source_files()
    inp,gen=OUT/"input",OUT/"generated"
    gp=gen/"geometry.elf"
    run("link-geometry",["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror",HERE/"geometry.c","-o",gp])
    native,_=run("actual-layout",[gp])
    geometry=inp/"geometry.json";geometry.write_bytes(native)
    mir=(inp/"compose.mir.txt").read_text()
    check={
        "original":("compose.mir.txt",mir,5,0),
        "shorter":("shorter.control.mir.txt",once(mir,"Copy(6), Constant(Int(U32), 5)","Copy(6), Constant(Int(U32), 4)"),4,0),
        "moved":("moved.control.mir.txt",once(mir,"Store(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 0)] }","Store(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 1)] }"),5,1),
    }
    invalid=inp/"foreign-layout.json"
    p=json.loads(native);p["pair"]=[8,1,0,4];invalid.write_text(json.dumps(p))
    controls={
        "wrong-condition":(once(mir,"Binary(Lt,","Binary(Le,"),geometry,"counted-switch schema"),
        "oversized-bound":(once(mir,"Copy(6), Constant(Int(U32), 5)","Copy(6), Constant(Int(U32), 65)"),geometry,"finite strict induction"),
        "zero-step":(once(mir,"Add(Strict), Int(U32), Copy(6), Constant(Int(U32), 1)","Add(Strict), Int(U32), Copy(6), Constant(Int(U32), 0)"),geometry,"finite strict induction"),
        "duplicate-case":(once(mir,"Arm([1])","Arm([0])"),geometry,"duplicate or unreachable"),
        "unreachable-case":(once(mir,"Arm([1])","Arm([5])"),geometry,"duplicate or unreachable"),
        "wrong-exit":(once(mir,"4:Exit(1)","4:Exit(0)"),geometry,"counted-switch schema"),
        "dead-address-use":(once(mir,"Return(Copy(3))","Return(Copy(2))"),geometry,"counted-switch schema"),
        "invalid-field":(once(mir,"Store(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 0)] }","Store(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 2)] }"),geometry,"invalid field"),
        "wrong-geometry":(mir,invalid,"unexpected native Pair geometry"),
    }
    for name,(body,abi,dialog) in controls.items():
        file=inp/(name+".mir.txt");file.write_text(body)
        dst=gen/(name+".S")
        stdout,stderr=run("refuse-"+name,[sys.executable,HERE/"emit_p1.py",file,abi,dst],2)
        ensure(not stdout and dialog.encode() in stderr and not dst.exists(),"no fail-closed refusal: "+name)
    pairs=corpus()
    stimulus=OUT/"oracle"/"requests.txt"
    stimulus.write_text("".join(f"{a} {b}\n" for a,b in pairs),encoding="ascii")
    results={}
    for mode,(name,body,bound,write_field) in check.items():
        path=inp/name
        if mode!="original": path.write_text(body,encoding="ascii")
        want=oracle(pairs,mode)
        (OUT/"oracle"/(mode+".expected")).write_bytes(want)
        if mode=="original":ensure(want==(inp/"expected.txt").read_bytes(),"algebraic source oracle differs from Stage5 original x64 output")
        binary=native_exe(mode,path,geometry,bound,write_field)
        t=OUT/"commands"/f"exec-{mode}.time"
        got,stderr=run("exec-"+mode,["/usr/bin/time","-v","-o",t,binary],stdin=stimulus)
        ensure(got==want and not stderr,"native output mismatch: "+mode)
        peak=re.search(r"Maximum resident set size \(kbytes\):\s+(\d+)",t.read_text())
        ensure(peak is not None and 0<=int(peak[1])<100000,"target RSS missing or over its measured scope")
        original=oracle(pairs,"original").splitlines()
        results[mode]={"rows":len(pairs),"bytes":len(got),"stdout_sha256":sha(got),"elf_sha256":sha(binary.read_bytes()),
            "max_rss_kib":int(peak[1]),"loop_limit":bound,"post_write_field":write_field,
            "rows_changed_from_original":sum(a!=b for a,b in zip(original,got.splitlines(),strict=True))}
    receipt={"architecture":"native AArch64 Linux","provenance_original_zip_sha256":PRODUCER_SHA,"provenance_original_zip_bytes":71553,
        "commit":head.decode().strip(),"actual_mir":PRODUCTS,"refused":sorted(controls),"results":results}
    (OUT/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(json.dumps(receipt,indent=2,sort_keys=True))

if __name__=="__main__": main()
