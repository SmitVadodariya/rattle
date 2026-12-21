#!/usr/bin/env python3
"""Compile authentic checked MIR and verify direct native AArch64 observations."""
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
OUT=ROOT/"array-native-evidence"
SOURCE_ARCHIVE=HERE/"k2-retained-inputs.zip"
SLICE_SHA="c52cd9b9d65c82bc12d585963aa4ca22691a9d7dbd62edc9f08fe0f34efaccca"
PRODUCT={
    "index-fixture.rt":"20568188eda42089bac59bf3fa99ec7bfc7b6f56876446b995cacc9602f162aa",
    "index-fixture.mir":"f244af059daa2344e817db7104636984d3a194a13eb98b27c647c021147523e4",
    "index.mir.txt":"6a354624784cacc642b177dddc65717888a9ceda596f1c8f8c87adbf5340d293",
    "expected.txt":"d146cb5cf8fcdc9b672ce9dc8385f039436d5fcf82d85581be363afc29df1e52",
}
BIAS=(0x10203040,0x11335577,0x77aa55cc,0x01234567,0x55667700,0xa5a5a5a5,0xe6e6ccbb)
EDGES=(0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff)
INDEX=(0,1,2,3,4,5,6,7,8,0xff,0x7fffffff,0x80000000,0xffffffff)
def digest(raw): return sha256(raw).hexdigest()
def need(ok,why):
    if not ok: raise RuntimeError(why)
def run(name,args,code=0,inputs=None):
    args=list(map(str,args))
    p=OUT/"commands"/name
    p.with_suffix(".command").write_text(shlex.join(args)+(f" < {inputs}" if inputs else "")+"\n")
    try:
        result=subprocess.run(args,cwd=ROOT,input=inputs.read_bytes() if inputs else None,timeout=60,capture_output=True)
        rc,stdout,stderr=result.returncode,result.stdout,result.stderr
    except subprocess.TimeoutExpired as err:
        rc,stdout,stderr=124,err.stdout or b"",(err.stderr or b"")+b"\ntimeout\n"
    p.with_suffix(".stdout").write_bytes(stdout)
    p.with_suffix(".stderr").write_bytes(stderr)
    p.with_suffix(".status").write_text(str(rc)+"\n")
    if rc!=code:
        print(stderr.decode(errors="replace"),file=sys.stderr)
        raise RuntimeError(f"{name}: status {rc} != {code}")
    return stdout,stderr

def genuine_inputs():
    need(digest(SOURCE_ARCHIVE.read_bytes())==SLICE_SHA,"source receipt slice changed")
    with ZipFile(SOURCE_ARCHIVE) as z:
        need(z.testzip() is None,"input preservation corrupt")
        for n in z.namelist():
            need("/" not in n and "\\" not in n and n not in (".",".."),"unsafe receipt paths")
            data=z.read(n)
            (OUT/"input"/n).write_bytes(data)
        for n,h in PRODUCT.items():
            need(digest(z.read(n))==h,"exact provenance mismatch: "+n)
        need(z.read("native-x64.txt")==z.read("interpret.stdout")==z.read("expected.txt"),"prior native and original interpreter outputs disagree")
        need(z.read("native.stderr")==z.read("interpret.stderr")==b"" and z.read("interpreter-result.txt")==b"returned 0\n","prior execution did not finish cleanly")

def original_corpus():
    points=list(product(INDEX,EDGES))
    s=39
    for i in range(4096):
        s=(s*1664525+1013904223) % 2**32
        j=s if i%2 else (s>>4)%10
        s=(s*1664525+1013904223) % 2**32
        points.append((j,s))
    return points

def wide_corpus():
    idx=(*range(12),0xffff,0xffffffff,0x100000000,0x100000006,0x100000007,
         0x7fffffffffffffff,0x8000000000000000,0x8000000000000006,0xfffffffffffffffe,0xffffffffffffffff)
    seeds=(*EDGES,*(0x01010101*n for n in range(256)))
    return list(product(idx,seeds))

def expected(rows,length):
    # Independent source-level model: the input vector may be wider than
    # the original x64 host driver produced, but the source uses LP64 usize.
    return "".join(f"{(seed^BIAS[j])%2**31 if 0<=j<length else 2**32-1}\n" for j,seed in rows).encode()

def variant(text):
    # Regional unit control on the actual admitted shape, not compiler output.
    # Keep the first three values, exchange the original extent for three, and
    # leave the other typed local declarations unused. No guarded access moves.
    s=text.replace("Const(7), Array","Const(3), Array").replace("Constant(Usize, 7)","Constant(Usize, 3)")
    s=re.sub(r"^1:Assign\((?:8|9|10|11), Binary\(BitXor,.*\n","",s,flags=re.M)
    return s.replace("Copy(7), Copy(8), Copy(9), Copy(10), Copy(11)","Copy(7)").replace("total_statements=18","total_statements=14")

def native_binary(mode,typed,count,geometry):
    generated=OUT/"generated"
    asm=generated/f"{mode}.S"
    elf=generated/f"{mode}.elf"
    run("emit-"+mode,[sys.executable,HERE/"emit_array.py",typed,geometry,asm])
    run("link-"+mode,["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-no-pie","-Wl,-z,noexecstack",HERE/"driver.c",asm,"-o",elf])
    headers,_=run("elf-"+mode,["readelf","-h","-W",elf])
    need(b"AArch64" in headers and b"EXEC" in headers,"not a native target command")
    text,_=run("disassemble-"+mode,["objdump","-dr","--disassemble=rattle_checked_array",elf])
    term=[]
    for line in text.splitlines():
        m=re.fullmatch(rb"\s*[0-9a-f]+:\s+[0-9a-f]+\s+([.a-z0-9]+)\s*(.*)",line)
        if m: term.append(m.groups())
    need(len(term)>6 and term[0][0]==b"cmp" and re.match(rb"x0,\s*#0x"+f"{count:x}".encode()+rb"\b",term[0][1]) and term[1][0] in (b"b.cs",b"b.hs"),"missing 64-bit unsigned bound before any access")
    stores=[arg for op,arg in term if op==b"str"]
    loads=[arg for op,arg in term if op==b"ldr"]
    need(len(stores)==count and loads==[b"w9, [sp, x0, lsl #2]"] and not {"bl","blr"} & {op.decode() for op,arg in term},"expected direct scaled in-frame load and initializers")
    return elf

def main():
    need(platform.system()=="Linux" and platform.machine()=="aarch64","this gate must directly run on Linux AArch64")
    for name in ["commands","input","generated","oracle"]:
        (OUT/name).mkdir(parents=True,exist_ok=True)
    command,err=run("host",["uname","-a"])
    version,_=run("toolchain",["gcc","--version"])
    arch,_=run("toolchain-target",["gcc","-dumpmachine"])
    revision,_=run("commit",["git","rev-parse","HEAD"])
    need(not err and arch==b"aarch64-linux-gnu\n","not a native Linux GNU toolchain")
    genuine_inputs()
    ip=OUT/"input"
    generated=OUT/"generated"
    geom_bin=generated/"abi.elf"
    run("link-abi",["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror",HERE/"geometry.c","-o",geom_bin])
    geom,_=run("measure-abi",[geom_bin])
    abi=OUT/"input"/"geometry.json"; abi.write_bytes(geom)
    raw=(ip/"index.mir.txt").read_text()
    other=ip/"three-cell-control.mir.txt";other.write_text(variant(raw))
    original_elf=native_binary("original",ip/"index.mir.txt",7,abi)
    three_elf=native_binary("three-cell-control",other,3,abi)
    cases={
        "guard-order":(raw.replace("Binary(Ge, Usize","Binary(Lt, Usize",1),abi,"unsigned bound"),
        "wrong-count":(raw.replace("Constant(Usize, 7)","Constant(Usize, 8)",1),abi,"element count"),
        "duplicate-init":(raw.replace("Assign(6, Binary","Assign(5, Binary",1),abi,"duplicate local"),
        "nonlocal-access":(raw.replace("projections: [Element(Copy(13))]","projections: [Element(Copy(0))]",1),abi,"bounded projection"),
        "invalid-disjoint-marker":(raw.replace("Constant(Int(U32), 4294967295)","Constant(Int(U32), 0)",1),abi,"sentinel could alias"),
        "after-close-access":(raw.replace("1:Assign(14, Load","0:EndStorage\n1:Assign(14, Load",1),abi,"scalar load"),
        "extra-body":(raw+"0:Extra\n",abi,"trailing typed instructions"),
    }
    invalid_geo=ip/"wrong-abi.json"; wrong=json.loads(geom); wrong["usize"]=[4,4]
    invalid_geo.write_text(json.dumps(wrong))
    cases["foreign-layout"]=(raw,invalid_geo,"unexpected actual AArch64 ABI geometry")
    for n,(value,geometry,expected_err) in cases.items():
        inp=ip/(n+".mir.txt")
        inp.write_text(value)
        out=generated/(n+".S")
        stdout,stderr=run("refuse-"+n,[sys.executable,HERE/"emit_array.py",inp,geometry,out],2)
        need(not stdout and expected_err.encode() in stderr and not out.exists(),"refusal did not occur before emission: "+n)
    results={}
    cases_runtime=[
        ("original-baseline",original_elf,7,original_corpus()),
        ("original-lp64",original_elf,7,wide_corpus()),
        ("three-cell-lp64",three_elf,3,wide_corpus()),
    ]
    for n,elf,count,rows in cases_runtime:
        txt=OUT/"oracle"/f"{n}.input"
        txt.write_text("".join(f"{a} {b}\n" for a,b in rows),encoding="ascii")
        er=expected(rows,count)
        (OUT/"oracle"/f"{n}.expected").write_bytes(er)
        if n=="original-baseline":
            need(er==(ip/"expected.txt").read_bytes(),"oracle is not the exact original observed sequence")
        timing=OUT/"commands"/f"exec-{n}.time"
        stdout,stderr=run("exec-"+n,["/usr/bin/time","-v","-o",timing,elf],inputs=txt)
        need(not stderr and stdout==er,"native output mismatch "+n)
        mem=re.search(r"Maximum resident set size \(kbytes\):\s+(\d+)",timing.read_text())
        need(mem is not None and int(mem[1])<100000,"unexpected target RSS")
        results[n]={"observations":len(rows),"accepted":sum(a<count for a,b in rows),"stdout_bytes":len(stdout),
            "stdout_sha256":digest(stdout),"max_rss_kib":int(mem[1]),"elf_sha256":digest(elf.read_bytes())}
    receipt={"architecture":"native AArch64 Linux","commit":revision.strip().decode(),"provenance_slice_sha256":SLICE_SHA,
        "actual_mir":PRODUCT,"observations":results,"refused_before_emission":sorted(cases)}
    (OUT/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(json.dumps(receipt,indent=2,sort_keys=True))

if __name__=="__main__": main()
