"""Exact K48 source-only packet => bounded mixed-width three-node graph. No RV64 binary linked."""
import hashlib,json,re,stat,struct,zipfile,io,subprocess,platform,sys,importlib
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[4]
D=ROOT/"universal/evidence/rv64-k48-graph-20261226"
CSHA="feb0948222c443968529566e511f117b588b3d23c9c3455126a3afb509d40051"
OSHA="4be63b7ad68b80e471ed0f98c7841281967f9b98e0b586e77db86eafa30e10c2"
VALID={"exact":51,"wrong_route":4,"wrong_tail":5}
FAULT={"cast_fault":"LossyCast","leaf_overflow":"Overflow","bridge_overflow":"Overflow"}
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
    want={"listall::main":(["route::adjust"]*3+["mixlib::mix"] if n==4 else ["route::adjust"]),"route::adjust":["mixlib::mix"],"mixlib::mix":[]}[sym]
    need(calls==want,"unmodified original x64 call graph")
def build(stage,arch):
    stage.mkdir(parents=True,exist_ok=False)
    cross=archive((D/"k48-graph-cross.zip").read_bytes(),CSHA,231,"manifest","./")
    wasm=archive((ROOT/"universal/research/k49/evidence/aarch64.zip").read_bytes(),"6dbf3f458e205b0e29b03ec986b059e352ddb07f3e140c5ea8d529c11fb42195",50,"SHA256SUMS")
    origin=archive(cross.read("original-k48.zip"),OSHA,169,"SHA256SUMS",extra=("terminal.tsv",))
    gate=json.loads(origin.read("gate.json"))
    need(origin.read("terminal.tsv")==b"complete\t0\n" and gate["source_witness_verified"] is True and gate["native_fault_equivalence"]=="FAIL_OR_UNPROVEN","source producer or known x64 mismatch missing")
    need(gate["graph"]=={"12657741053890004266":[], "1944560504946820345":["12657741053890004266"], "5209923313332352725":["12657741053890004266","1944560504946820345"]},"sealed acyclic graph")
    vendor=stage/"generator";vendor.mkdir()
    for n in ("lower.py","build.py","validate.py","fault.c","trace.c","trace.h","x64-entry.S"):
        (vendor/n).write_bytes(cross.read("src/rv64-k48-graph/"+n))
    (stage/"memory.c").write_bytes(cross.read("src/k19-entry/memory.c"))
    sys.path.insert(0,str(vendor));lower=importlib.import_module("lower")
    receipt={};count_inputs=0
    for k in ("leaf","bridge",*CASES):
        g=gate[k] if k in ("leaf","bridge") else gate["cases"][k]
        role=k if k in ("leaf","bridge") else "root"
        for name,key in [(".rt","source"),(".mir","mir"),(".jsonl","typed")]:need(h(origin.read(k+name))==g[key] and origin.read(k+name)==wasm.read(k+name),"original source gate and K49 same source")
        suffixes=[".rt",".mir",".jsonl",".status",".stderr"]
        if role=="root":
            expect=VALID.get(k,43);calls=4 if k in VALID else 1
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
        body=lower.Lower(pkt,role).compile();need(body.encode()==cross.read(k+".c"),"regenerated C differs");(stage/(k+".c")).write_text(body)
        count=lower.negative(pkt,role)
        need(count==(4 if role=="leaf" else 11 if role=="bridge" else 15 if k in VALID else 7),"typed negative admissions "+k)
        receipt[k]={"source_sha256":g["source"],"mir_sha256":g["mir"],"typed_sha256":g["typed"],"generated_sha256":h(body.encode()),"rejected_typed_mutations":count}
        if role=="root":
            for sym,stem in (("listall::main","root"),("route::adjust","bridge"),("mixlib::mix","leaf")):
                txt=cross.read(k+"-original-"+stem+".s").decode();original_x64_shape(txt,sym,calls)
                (stage/(k+"-original-"+stem+".s")).write_text(txt)
                if arch=="x86_64":
                    fresh=subprocess.check_output(["objdump","-d","--disassemble="+sym,str(stage/(k+".native.elf"))],text=True)
                    original_x64_shape(fresh,sym,calls);(stage/(k+"-fresh-original-"+stem+".s")).write_text(fresh)
    for n,s in (("original-gate.json","gate.json"),("source-reader.rt","reader.rt"),("original-manifest.txt","SHA256SUMS"),("original-terminal.tsv","terminal.tsv")):
        need(cross.read(n)==origin.read(s),"original gate archive divergence");(stage/n).write_bytes(origin.read(s));count_inputs+=1
    need(count_inputs==92,"original input count")
    (stage/"refusals.json").write_text(json.dumps(receipt,indent=2)+"\n")
    (stage/"source-receipt.json").write_text(json.dumps({"original_k48_zip_sha256":OSHA,"prior_cross_sha256":CSHA,"original_source_inputs":count_inputs,"original_members":169,"original_manifest_entries":167,"wasm_members":50,"wasm_manifest_entries":49,"wasm_typed_inputs":24,"typed_refusal_observations":sum(x["rejected_typed_mutations"] for x in receipt.values()),"target_scope":"source-only mixed signed/unsigned acyclic graph; native fault guards are outside original defined-input theorem, no x64 fault parity"},indent=2)+"\n")
    (stage/"prior-host-results.json").write_bytes(cross.read("host-results.json"))
    (stage/"prior-wasm-observations.json").write_bytes(wasm.read("observations.json"))
    (stage/"prior-wasm-manifest.txt").write_bytes(wasm.read("SHA256SUMS"))
    for k in CASES:(stage/(k+".prior-wasm.trace.i32le")).write_bytes(wasm.read(k+".trace.i32le"))
    for k in CASES:
        for obs in ("","-observe"):
            n=k+"-host"+obs+".stderr";(stage/n).write_bytes(cross.read(n))
def compile(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not actual native architecture")
    entry=Path(__file__).with_name("aarch64-entry.S") if arch=="aarch64" else stage/"generator/x64-entry.S"
    probe=Path(__file__).with_name("probe-"+arch+".S")
    flags=["-O2","-ffreestanding","-fno-builtin","-fno-tree-loop-distribute-patterns","-fno-stack-protector","-fno-pic","-fno-pie","-fno-lto","-fno-optimize-sibling-calls","-ffunction-sections","-fdata-sections","-Wall","-Wextra","-Werror","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-nostdlib","-nostartfiles","-nodefaultlibs","-static","-no-pie","-Wl,--gc-sections,--build-id=none,-z,noexecstack,-e,_start","-I"+str(stage/"generator")]
    if arch=="aarch64":flags+=["-mno-outline-atomics"]
    commands=[]
    for k in (*CASES,"signed-probe","signed-probe-sign-erased","signed-probe-high-clean","signed-probe-high-dirty"):
        for obs in ((True,) if k.startswith("signed-probe") else (False,True)):
            name=k+("-observe" if obs else "");out=stage/(name+".elf")
            root=Path(__file__).with_name("probe.c") if k.startswith("signed-probe") else stage/(k+".c")
            extra=["-DRATTLE_TRACE=1"] if obs else []
            if k.startswith("signed-probe"):extra+=[str(probe)]
            if k.endswith("sign-erased"):extra+=["-DNEGATIVE_ERASE_SIGN=1"]
            if k.endswith("high-dirty"):extra+=["-DPROBE_HIGH_U16=1","-DPROBE_HIGH_DIRTY=1"]
            if k.endswith("high-clean"):extra+=["-DPROBE_HIGH_U16=1"]
            cmd=["cc",*flags,str(entry),str(stage/"memory.c"),str(stage/"generator/fault.c"),str(stage/"generator/trace.c"),str(stage/"leaf.c"),str(stage/"bridge.c"),str(root),*extra,"-o",str(out)]
            subprocess.run(cmd,check=True);commands.append(cmd)
            need(not subprocess.check_output(["nm","-u",str(out)]),"freestanding undefined symbol")
            info=subprocess.check_output(["readelf","-h","-l",str(out)]);need(b"INTERP" not in info,"unexpected ELF interpreter");(stage/(name+".elf.info")).write_bytes(info)
            symbols=[("main","rattle_lowered_main"),("leaf","original_mix"),("bridge","original_adjust"),("entry","_start"),("fault","typed_fault"),("abort","rv64_linux_panic_abort")]
            if k.startswith("signed-probe"):symbols += [("probe-clean","probe_clean"),("probe-dirty","probe_dirty"),("probe-erased","probe_erase_sign")]
            for f,sym in symbols:(stage/(name+"."+f)).write_bytes(subprocess.check_output(["objdump","-d","--disassemble="+sym,str(out)]))
    (stage/"compile-commands.json").write_text(json.dumps(commands,indent=2)+"\n")
if __name__=="__main__":
    stage=Path(sys.argv[1]);arch=sys.argv[2];build(stage,arch);compile(stage,arch)
