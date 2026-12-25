"""Native structured Loop/Block/Exit replay of the actual K44 source-only packet.
Exact prior narrow lowerer reused; no RV64 binary or target code is linked.
"""
import hashlib,json,re,stat,struct,zipfile,io,subprocess,platform,sys,importlib
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[4]
D=ROOT/"universal/evidence/rv64-k44-loop-20261226"
CSHA="b1f82869fd82a8393d70daeb3f0f3f54f6199fd9524886cff4273f4e409df8f6"
OSHA="516a2e5f5837041d76648ebe677fff86efc0e5a6d0b347cf97a0782a23c4c889"
CASES=("exact","swapped","wrong_high")
EXPECT={"exact":33,"swapped":4,"wrong_high":5}
def h(b):return hashlib.sha256(b).hexdigest()
def need(x,why):
    if not x:raise ValueError(why)
def archive(data,sha,count,manifest,prefix="",extra=()):
    need(h(data)==sha,"archive digest");z=zipfile.ZipFile(io.BytesIO(data));names=z.namelist()
    need(len(names)==len(set(names))==count and z.testzip() is None,"archive integrity")
    for i in z.infolist():
        p=PurePosixPath(i.filename);need(not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(i.external_attr>>16),"unsafe member")
    hs={}
    for line in z.read(manifest).decode().splitlines():
        digest,n=line.split("  ",1);need(n.startswith(prefix),"manifest prefix");n=n[len(prefix):]
        need(n not in hs and h(z.read(n))==digest,"manifest mismatch "+n);hs[n]=digest
    need(set(names)==set(hs)|{manifest,*extra},"unmanifested input")
    return z
def original_x64_shape(text,sym):
    need("<"+sym+">" in text,"original native symbol")
    calls=re.findall(r"\bcall\w*\s+[^\n]*<([^>]+)>",text)
    need(calls==(["mixlib::mix"]*4 if sym=="listall::main" else []),"unmodified original x64 call graph")
def build(stage,arch):
    stage.mkdir(parents=True,exist_ok=False)
    cross=archive((D/"k44-loop-cross.zip").read_bytes(),CSHA,112,"manifest","./")
    origin=archive(cross.read("original-k44.zip"),OSHA,96,"SHA256SUMS",extra=("terminal.tsv",))
    need(origin.read("terminal.tsv")==b"complete\t0\n","original compiler producer incomplete")
    vendor=stage/"generator";vendor.mkdir()
    for n in ("lower.py","build.py","validate.py","trace.c","trace.h","x64-entry.S"):
        (vendor/n).write_bytes(cross.read("src/rv64-k44-loop/"+n))
    (stage/"memory.c").write_bytes(cross.read("src/k19-entry/memory.c"))
    sys.path.insert(0,str(vendor));lower=importlib.import_module("lower")
    gate=json.loads(origin.read("gate.json"));receipt={}
    for k in ("helper",*CASES):
        g=gate["helper"] if k=="helper" else gate["cases"][k]
        for name,key in [(".rt","source"),(".mir","mir"),(".jsonl","typed")]:need(h(origin.read(k+name))==g[key],"original source gate")
        suffixes=[".rt",".mir",".jsonl",".status",".stderr"]
        if k!="helper":
            need(g["call_sites"]==4 and g["result"]==EXPECT[k] and h(origin.read(k+".native.elf"))==g["native"],"original x64 witness")
            need(origin.read(k+".native.status")==f"{EXPECT[k]}\n".encode() and origin.read(k+".interp.status")==f"returned {EXPECT[k]}\n".encode(),"original reference states")
            need(all(not origin.read(k+n) for n in [".native.err",".native.out",".interp.err",".interp.out"]),"unexpected original stream")
            suffixes += [".native.elf",".native.status",".native.out",".native.err",".interp.status",".interp.out",".interp.err"]
        for suffix in suffixes:
            n=k+suffix;need(origin.read(n)==cross.read(n),"exact prior source differs "+n);(stage/n).write_bytes(origin.read(n))
        pkt=lower.records(origin.read(k+".jsonl"))
        need(pkt[0]["kind"]=="source-only" and pkt[0]["target_authorized"] is False,"original source-only flag must remain")
        body=lower.Lower(pkt,k=="helper").compile();need(body.encode()==cross.read(k+".c"),"regenerated C differs")
        (stage/(k+".c")).write_text(body)
        count=lower.negative(pkt,k=="helper");need(count==(4 if k=="helper" else 11),"typed negative admissions")
        receipt[k]={"source_sha256":g["source"],"mir_sha256":g["mir"],"typed_sha256":g["typed"],"generated_sha256":h(body.encode()),"rejected_typed_mutations":count}
        if k!="helper":
            for sym,stem in (("listall::main","root"),("mixlib::mix","helper")):
                txt=cross.read(k+"-original-"+stem+".s").decode();original_x64_shape(txt,sym)
                (stage/(k+"-original-"+stem+".s")).write_text(txt)
                if arch=="x86_64":
                    fresh=subprocess.check_output(["objdump","-d","--disassemble="+sym,str(stage/(k+".native.elf"))],text=True)
                    original_x64_shape(fresh,sym);(stage/(k+"-fresh-original-"+stem+".s")).write_text(fresh)
    for n,src in (("original-gate.json","gate.json"),("source-reader.rt","reader.rt"),("original-manifest.txt","SHA256SUMS"),("original-terminal.tsv","terminal.tsv")):
        need(cross.read(n)==origin.read(src),"original gate archive divergence");(stage/n).write_bytes(origin.read(src))
    (stage/"refusals.json").write_text(json.dumps(receipt,indent=2)+"\n")
    (stage/"source-receipt.json").write_text(json.dumps({"original_k44_zip_sha256":OSHA,"prior_cross_sha256":CSHA,"original_source_inputs":41,"original_members":96,"original_manifest_entries":94,"typed_refusal_observations":37,"target_scope":"source-only packet; explicit bounded native ARM64 admission with exact original types and loops"},indent=2)+"\n")
    (stage/"prior-host-results.json").write_bytes(cross.read("host-results.json"))
    for k in CASES:
        for obs in ("","-observe"):
            n=k+"-host"+obs+".stderr";(stage/n).write_bytes(cross.read(n))
    # A separate target-only negative control intentionally sends inner Exit(1)
    # to the wrong surrounding block. Original typed packet never changed.
    # Its return value happens still to be 33, but the required trace must fail.
    src=(stage/"exact.c").read_text();bad="TRACE('X',2,1,0);\ngoto block_2;"
    need(src.count(bad)==1,"unique original inner exit")
    (stage/"wrong-exit.c").write_text(src.replace(bad,"TRACE('X',0,1,0);\ngoto block_0;"))
def compile(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not native architecture")
    entry=Path(__file__).with_name("aarch64-entry.S") if arch=="aarch64" else stage/"generator/x64-entry.S"
    flags=["-O2","-ffreestanding","-fno-builtin","-fno-tree-loop-distribute-patterns","-fno-stack-protector","-fno-pic","-fno-pie","-fno-lto","-fno-optimize-sibling-calls","-ffunction-sections","-fdata-sections","-Wall","-Wextra","-Werror","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-nostdlib","-nostartfiles","-nodefaultlibs","-static","-no-pie","-Wl,--gc-sections,--build-id=none,-z,noexecstack,-e,_start","-I"+str(stage/"generator")]
    if arch=="aarch64":flags+=["-mno-outline-atomics"]
    commands=[]
    for k in (*CASES,"wrong-exit"):
        for obs in ((True,) if k=="wrong-exit" else (False,True)):
            name=k+("-observe" if obs else "");out=stage/(name+".elf")
            extra=["-DRATTLE_TRACE=1",str(stage/"generator/trace.c")] if obs else []
            if k=="wrong-exit":extra+=["-Wno-error=unused-label"]  # deliberate synthetic retarget leaves old label unreferenced
            cmd=["cc",*flags,str(entry),str(stage/"memory.c"),str(stage/"helper.c"),str(stage/(k+".c")),*extra,"-o",str(out)]
            subprocess.run(cmd,check=True);commands.append(cmd)
            need(not subprocess.check_output(["nm","-u",str(out)]),"freestanding undefined symbol")
            info=subprocess.check_output(["readelf","-h","-l",str(out)]);need(b"INTERP" not in info,"unexpected ELF interpreter");(stage/(name+".elf.info")).write_bytes(info)
            for f,sym in (("main","rattle_lowered_main"),("helper","original_mix"),("entry","_start")):
                (stage/(name+"."+f)).write_bytes(subprocess.check_output(["objdump","-d","--disassemble="+sym,str(out)]))
    (stage/"compile-commands.json").write_text(json.dumps(commands,indent=2)+"\n")
if __name__=="__main__":
    stage=Path(sys.argv[1]);arch=sys.argv[2];build(stage,arch);compile(stage,arch)
