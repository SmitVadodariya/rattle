"""Exact K50 authentic source-only bounded non-tail recursion. No RV64 binary linked."""
import hashlib,json,re,stat,struct,zipfile,io,subprocess,platform,sys,importlib
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[4]
D=ROOT/"universal/evidence/rv64-k50-recursion-20261226"
CSHA="4add8a7d6ab10ce6ec388f19a519cbbdb60eeb7236700f861ab56d3834d41364"
OSHA="7d4b2154b8933a50c607b5be162cf546f2e97753178c9262b1bfc843102a6fca"
VALID={"exact":61,"wrong_first":4,"wrong_tail":8}
FAULT={"overflow_max":"Overflow","overflow_inner":"Overflow"}
FAULT_NATIVE={"overflow_max":41,"overflow_inner":43}
CASES=tuple(VALID)+tuple(FAULT)
def h(b):return hashlib.sha256(b).hexdigest()
def need(x,why):
    if not x:raise ValueError(why)
def archive(data,sha,count,manifest,prefix="",extra=()):
    need(h(data)==sha,"archive digest");z=zipfile.ZipFile(io.BytesIO(data));names=z.namelist()
    need(len(names)==len(set(names))==count and z.testzip() is None,"archive integrity")
    for i in z.infolist():
        p=PurePosixPath(i.filename);need(not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(i.external_attr>>16) and i.file_size<2<<20,"unsafe member")
    hs={}
    for line in z.read(manifest).decode().splitlines():
        digest,n=line.split("  ",1);need(n.startswith(prefix),"manifest prefix");n=n[len(prefix):]
        need(n not in hs and h(z.read(n))==digest,"manifest mismatch "+n);hs[n]=digest
    need(set(names)==set(hs)|{manifest,*extra},"unmanifested input")
    return z
def original_x64_shape(text,sym,n):
    need("<"+sym+">" in text,"original native symbol")
    calls=re.findall(r"\bcall\w*\s+[^\n]*<([^>]+)>",text)
    want=["recfold::sum"]*(n if sym=="listall::main" else 1)
    need(calls==want,"unmodified original x64 call graph")
def build(stage,arch):
    stage.mkdir(parents=True,exist_ok=False)
    cross=archive((D/"k50-recursion-cross.zip").read_bytes(),CSHA,177,"manifest","./")
    wasm=archive((ROOT/"universal/research/k51/evidence/aarch64.zip").read_bytes(),"69ffad5e8cbadda4a8d18b8745a416c4e8ffd09f5b60b1254e5eba76c2a1b74d",42,"SHA256SUMS")
    origin=archive(cross.read("original-k50.zip"),OSHA,137,"SHA256SUMS",extra=("terminal.tsv",))
    gate=json.loads(origin.read("gate.json"))
    need(origin.read("terminal.tsv")==b"complete\t0\n" and gate["source_witness_verified"] is True and gate["native_fault_equivalence"]=="FAIL_OR_UNPROVEN","source producer or known x64 mismatch missing")
    need(gate["recurrence_observed"]==dict(item="10120499857636372731",rank_parameter=0,rank_local=4,decrement_definition_row=20,recursive_call_row=21,bias_parameter_unchanged=True),"sealed actual recursion rank and bias")
    vendor=stage/"generator";vendor.mkdir()
    for n in ("lower.py","build.py","validate.py","fault.c","trace.c","trace.h","x64-entry.S"):
        (vendor/n).write_bytes(cross.read("src/rv64-k50-recursion/"+n))
    (stage/"memory.c").write_bytes(cross.read("src/k19-entry/memory.c"))
    sys.path.insert(0,str(vendor));lower=importlib.import_module("lower")
    receipt={};count_inputs=0
    for k in ("helper",*CASES):
        g=gate[k] if k=="helper" else gate["cases"][k]
        role=k if k=="helper" else "root"
        for name,key in [(".rt","source"),(".mir","mir"),(".jsonl","typed")]:need(h(origin.read(k+name))==g[key] and origin.read(k+name)==wasm.read(k+name),"original source gate and K51 same source")
        suffixes=[".rt",".mir",".jsonl",".status",".stderr"]
        if role=="root":
            expect=VALID[k] if k in VALID else FAULT_NATIVE[k];calls=5 if k in VALID else 1
            need(g["call_sites"]==calls and g["native_exit"]==expect and h(origin.read(k+".native.elf"))==g["native"],"sealed original x64 witness")
            need(origin.read(k+".native.status")==f"{expect}\n".encode() and origin.read(k+".interp-process.status")==b"0\n","original process statuses")
            if k in VALID:need(origin.read(k+".interp.status")==f"returned {expect}\n".encode() and g["native_fault_equivalence"]=="not_applicable","original valid parity")
            else:
                need(g["native_fault_equivalence"]=="FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED" and g["official_interpreter"]=="faulted: "+FAULT[k],"original mismatch")
                want=f"faulted: {FAULT[k]}\n"+"\n".join(g["official_stack"])+"\n"
                need(origin.read(k+".interp.status")==want.encode(),"exact official fault stack")
            need(all(not origin.read(k+n) for n in [".native.err",".native.out",".interp.err",".interp.out"]),"unexpected original stream")
            suffixes += [".native.elf",".native.status",".native.out",".native.err",".interp.status",".interp-process.status",".interp.out",".interp.err"]
        for suffix in suffixes:
            n=k+suffix;need(origin.read(n)==cross.read(n),"exact prior source differs "+n);(stage/n).write_bytes(origin.read(n));count_inputs+=1
        pkt=lower.records(origin.read(k+".jsonl"))
        need(pkt[0]["kind"]=="source-only" and pkt[0]["target_authorized"] is False,"original source-only flag must remain")
        body=lower.helper(pkt) if k=="helper" else lower.Lower(pkt).compile();need(body.encode()==cross.read(k+".c"),"regenerated C differs");(stage/(k+".c")).write_text(body)
        count=lower.negative(pkt,k=="helper")
        need(count==(11 if k=="helper" or k in VALID else 6),"typed negative admissions "+k)
        receipt[k]={"source_sha256":g["source"],"mir_sha256":g["mir"],"typed_sha256":g["typed"],"generated_sha256":h(body.encode()),"rejected_typed_mutations":count}
        if role=="root":
            for sym,stem in (("listall::main","root"),("recfold::sum","helper")):
                txt=cross.read(k+"-original-"+stem+".s").decode();original_x64_shape(txt,sym,calls)
                (stage/(k+"-original-"+stem+".s")).write_text(txt)
                if arch=="x86_64":
                    fresh=subprocess.check_output(["objdump","-d","--disassemble="+sym,str(stage/(k+".native.elf"))],text=True)
                    original_x64_shape(fresh,sym,calls);(stage/(k+"-fresh-original-"+stem+".s")).write_text(fresh)
    for n,s in (("original-gate.json","gate.json"),("source-reader.rt","reader.rt"),("original-manifest.txt","SHA256SUMS"),("original-terminal.tsv","terminal.tsv")):
        need(cross.read(n)==origin.read(s),"original gate archive divergence");(stage/n).write_bytes(origin.read(s));count_inputs+=1
    need(count_inputs==74,"original input count")
    (stage/"refusals.json").write_text(json.dumps(receipt,indent=2)+"\n")
    (stage/"source-receipt.json").write_text(json.dumps({"original_k50_zip_sha256":OSHA,"prior_cross_sha256":CSHA,"original_source_inputs":count_inputs,"original_members":137,"original_manifest_entries":135,"wasm_members":42,"wasm_manifest_entries":41,"wasm_typed_inputs":18,"typed_refusal_observations":sum(x["rejected_typed_mutations"] for x in receipt.values()),"target_scope":"source-only bounded non-tail recursion; native fault guards are outside original defined-input theorem, no x64 fault parity"},indent=2)+"\n")
    (stage/"prior-host-results.json").write_bytes(cross.read("host-results.json"))
    (stage/"prior-wasm-observations.json").write_bytes(wasm.read("observations.json"))
    (stage/"prior-wasm-manifest.txt").write_bytes(wasm.read("SHA256SUMS"))
    for k in CASES:(stage/(k+".prior-wasm.trace.u16le")).write_bytes(wasm.read(k+".trace.u16le"))
    for k in CASES:
        for obs in ("","-observe"):
            n=k+"-host"+obs+".stderr";(stage/n).write_bytes(cross.read(n))
def compile(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not actual native architecture")
    entry=Path(__file__).with_name("aarch64-entry.S") if arch=="aarch64" else stage/"generator/x64-entry.S"
    flags=["-O2","-ffreestanding","-fno-builtin","-fno-tree-loop-distribute-patterns","-fno-stack-protector","-fno-pic","-fno-pie","-fno-lto","-fno-optimize-sibling-calls","-ffunction-sections","-fdata-sections","-Wall","-Wextra","-Werror","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-nostdlib","-nostartfiles","-nodefaultlibs","-static","-no-pie","-Wl,--gc-sections,--build-id=none,-z,noexecstack,-e,_start","-I"+str(stage/"generator")]
    if arch=="aarch64":flags+=["-mno-outline-atomics"]
    source=(stage/"helper.c").read_text()
    mutations={"same-rank":("original_sum(next,bias)","original_sum((uint8_t)(next+1u),bias)"),"double-decrement":("original_sum(next,bias)","original_sum((uint8_t)(next-1u),bias)"),"changed-bias":("original_sum(next,bias)","original_sum(next,(uint16_t)(bias+1u))"),"short-depth-cap":("require(depth<256)","require(depth<255)")}
    for k,(old,new) in mutations.items():
        need(source.count(old)==1,"unique synthetic mutation target");(stage/(k+".helper.c")).write_text(source.replace(old,new))
    commands=[]
    for k in (*CASES,*mutations):
        for obs in ((True,) if k in mutations else (False,True)):
            name=k+("-observe" if obs else "");out=stage/(name+".elf")
            root=Path(__file__).with_name("probe.c") if k in mutations else stage/(k+".c")
            extra=["-DRATTLE_TRACE=1"] if obs else []
            if k=="short-depth-cap":extra+=["-DSHORT_CAP=1"]
            helper=stage/(k+".helper.c") if k in mutations else stage/"helper.c"
            cmd=["cc",*flags,str(entry),str(stage/"memory.c"),str(stage/"generator/fault.c"),str(stage/"generator/trace.c"),str(helper),str(root),*extra,"-o",str(out)]
            subprocess.run(cmd,check=True);commands.append(cmd)
            need(not subprocess.check_output(["nm","-u",str(out)]),"freestanding undefined symbol")
            info=subprocess.check_output(["readelf","-h","-l",str(out)]);need(b"INTERP" not in info,"unexpected ELF interpreter");(stage/(name+".elf.info")).write_bytes(info)
            symbols=[("main","rattle_lowered_main"),("helper","original_sum"),("entry","_start"),("fault","typed_fault"),("abort","rv64_linux_panic_abort")]
            for f,sym in symbols:(stage/(name+"."+f)).write_bytes(subprocess.check_output(["objdump","-d","--disassemble="+sym,str(out)]))
    (stage/"compile-commands.json").write_text(json.dumps(commands,indent=2)+"\n")
if __name__=="__main__":
    stage=Path(sys.argv[1]);arch=sys.argv[2];build(stage,arch);compile(stage,arch)
