"""Native LP64 replay of the exact original four-function compiler source closure.
Original producer receipt and prior immutable lowering are reused; no RV64 ELF or code enters the link.
"""
import hashlib,json,re,stat,struct,zipfile,io,subprocess,sys,importlib
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[4]
D=ROOT/"universal/evidence/rv64-mixed-width-route-20261226"
O=ROOT/"universal/evidence/rv64-native-panic-20261225"
CSHA="6bc8c42e937e1d1abb82760f073774ffd3f8ad18494de7b6a132344f9ba6b9ba"
OSHA="42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a"
PSHA="eb4be1f933bfb91ce29f82f4fd3675a34c57288d205de89c65cb34d74475a758"
KS=("addok","addfail","subok","subfail","tag2","tag255")
FUN=("checked_add","checked_sub","route","main")
def h(b):return hashlib.sha256(b).hexdigest()
def need(ok,why):
    if not ok:raise ValueError(why)
def exact(data,digest,count,manifest=None,prefix=""):
    need(h(data)==digest,"archive provenance");z=zipfile.ZipFile(io.BytesIO(data));names=z.namelist()
    need(len(names)==len(set(names))==count and z.testzip() is None,"archive integrity")
    for m in z.infolist():
        p=PurePosixPath(m.filename);need(not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(m.external_attr>>16),"unsafe archive member")
    if manifest:
        items={}
        for line in z.read(manifest).decode().splitlines():
            digest,n=line.split("  ",1);need(n.startswith(prefix),"manifest prefix");n=n[len(prefix):]
            need(n not in items and h(z.read(n))==digest,"manifest "+n);items[n]=digest
        need(set(names)==set(items)|{manifest},"manifest incomplete")
    return z
def original_file(raw,k,texts):
    name=f"build/capsule/route-{k}.rt".encode();pattern=bytes([len(name)])+name+bytes(255-len(name));off=raw.find(pattern)
    need(off>=0 and raw.find(pattern,off+1)<0 and raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==62,"unique genuine original source File")
    phoff=struct.unpack_from("<Q",raw,32)[0];ents,count=struct.unpack_from("<HH",raw,54);va=[]
    for i in range(count):
        t,flags,po,pv,_,size,_,_=struct.unpack_from("<IIQQQQQQ",raw,phoff+i*ents)
        if t==1 and flags==4 and po<=off and off+256<=po+size:va.append(pv+off-po)
    need(len(va)==1,"File is not readonly PT_LOAD")
    for sym in ("checked_add","checked_sub"):
        need(re.search(r"\blea\w*\s+[^\n]*\(%rip\)[^\n]*#\s*"+format(va[0],"x")+r"\b",texts[sym]),"missing actual original x64 File reference")
    for f,want in {"checked_add":["core::panicking::failed_operator_at"],"checked_sub":["core::panicking::failed_operator_at"],"route":["route_fixture::checked_add","route_fixture::checked_sub"],"main":["std::rt::enter_main","route_fixture::route","std::rt::leave_main"]}.items():
        found=re.findall(r"\bcall\w*\s+[^\n]*<([^>]+)>",texts[f]);need(found==want,"original native x64 call graph")
    return list(struct.unpack("<32Q",pattern))
def build(stage,arch):
    stage.mkdir(parents=True,exist_ok=False)
    c=exact((D/"route-cross.zip").read_bytes(),CSHA,245,"manifest","./")
    o=exact((O/"cross-exact.zip").read_bytes(),OSHA,146,"input.sha256")
    t=exact(c.read("original-producer.zip"),PSHA,108)
    failure=(D/"first-producer-failure.zip").read_bytes()
    need((len(failure),h(failure))==(22281,"2f640cca8eb50f1bbd79599bbe5d4d84f196a3e35a11d9877b7a43db65001ca1"),"first reader failure pin")
    with zipfile.ZipFile(io.BytesIO(failure)) as failed:
        need(failed.testzip() is None,"first producer CRC")
        (stage/"first-producer-terminal.tsv").write_bytes(failed.read("terminal.tsv"))
    vendor=stage/"generator";vendor.mkdir()
    for n in ("emit.py","materialize.py","build.py","validate.py","trace.c","trace.h","x64-entry.S"):
        (vendor/n).write_bytes(c.read("src/rv64-route-run/"+n))
    for n in ("verify_oracles.py","lower_core.py"):
        (vendor/n).write_bytes(c.read("src/rv64-width-panic/"+n))
        need((vendor/n).read_bytes()==(O/"source/rv64-width-panic"/n).read_bytes(),"source generator drift")
    (stage/"memory.c").write_bytes(c.read("src/k19-entry/memory.c"))
    for n in ("panicking-link.rt","panicking.rt","core-panic-typed.txt","core-mir.sha256","process.rt","authentic-enter.txt","authentic-leave.txt","generated-lp64-stream.c","generated-writer.c"):
        need(c.read(n)==o.read(n),"original source/core drift");(stage/n).write_bytes(o.read(n))
    sys.path.insert(0,str(vendor));emit=importlib.import_module("emit");v=importlib.import_module("verify_oracles");core=importlib.import_module("lower_core")
    v.valid_typed_panic_core(stage)
    need("entry=std::rt::enter_main\titem=18098866507862808553" in (stage/"authentic-enter.txt").read_text() and "entry=std::rt::leave_main\titem=7110896757933255108" in (stage/"authentic-leave.txt").read_text(),"root lifecycle receipts")
    first,_,marker,close,tail,_=v.literals(stage)
    f=re.search(r"const fn failure\(reason: u8\).*?^\}",(stage/"panicking.rt").read_text(),re.M|re.S)
    found=dict(re.findall(r'^        ([01]) => "([^"]+)",',f[0],re.M));need(set(found)=={"0","1"},"original two reason source")
    literals={"first":first,"marker":marker,"close_text":close,"tail_text":tail,"sub_overflow":found["1"].encode("ascii"),"add_overflow":found["0"].encode("ascii")}
    txt="\n".join("static const uint8_t "+k+"[]={"+",".join(map(str,b))+"};" for k,b in literals.items())
    (stage/"core.c").write_text(core.template.replace("if(reason!=0","if(reason>1").replace("end=append(msg,sizeof msg,end,add_overflow,sizeof add_overflow);","if(reason==0)end=append(msg,sizeof msg,end,add_overflow,sizeof add_overflow);else end=append(msg,sizeof msg,end,sub_overflow,sizeof sub_overflow);").replace("failure(0)","failure(0/1)").replace("@@LITERALS@@",txt))
    need((stage/"core.c").read_bytes()==c.read("core.c"),"regenerated core reporter drift")
    receipts={}
    for k in KS:
        for suffix in (".rt",".mir","-native.elf","-native.stdout","-native.stderr","-native.status","-interpreter-result.txt","-checked_add.jsonl","-checked_sub.jsonl","-route.jsonl","-main.jsonl"):
            n=k+suffix;need(t.read(n)==c.read(n),"actual producer input drift "+n);(stage/n).write_bytes(t.read(n))
        texts={f:c.read(k+"-original-"+f+".s").decode() for f in FUN}
        words=original_file(t.read(k+"-native.elf"),k,texts)
        if arch=="x86_64":
            fresh={f:subprocess.check_output(["objdump","-d","--disassemble=route_fixture::"+f,str(stage/(k+"-native.elf"))],text=True) for f in texts}
            need(words==original_file(t.read(k+"-native.elf"),k,fresh),"fresh native x64 static locator differs")
            for f,txt in fresh.items():(stage/(k+"-fresh-original-"+f+".s")).write_text(txt)
        need(words==json.loads(c.read(k+"-static.json")),"prior File words")
        for f,txt in texts.items():(stage/(k+"-original-"+f+".s")).write_text(txt)
        (stage/(k+"-static.json")).write_text(json.dumps(words)+"\n")
        pkt={f:emit.rows(t.read(k+"-"+f+".jsonl")) for f in texts};src=t.read(k+".rt");code=emit.lower(pkt,words,src)
        neg=emit.negative(pkt,words,src);need(neg==16,"negative admissions")
        for f,txt in code.items():
            need(txt.encode()==c.read(k+"-"+f+".c"),"exact regenerated typed C "+f);(stage/(k+"-"+f+".c")).write_text(txt)
        receipts[k]={"refused_typed_mutations":neg,"source_sha":h(src),"packed_mir_sha":h(t.read(k+".mir")),"packets":{f:h(t.read(k+"-"+f+".jsonl")) for f in pkt},"generated_c":{f:h(txt.encode()) for f,txt in code.items()}}
    (stage/"refusals.json").write_text(json.dumps(receipts,indent=2)+"\n")
    (stage/"prior-host-results.json").write_bytes(c.read("host-results.json"))
    (stage/"source-receipt.json").write_text(json.dumps({"producer_archive_sha256":PSHA,"original_core_archive":OSHA,"prior_cross_archive":CSHA,"original_source_inputs":66,"original_typed_packets":24,"regenerated_source_function_bodies":24,"negative_mutations":96,"first_reader_failure_sha256":h(failure),"scope":"genuine source-specific composition roots, no C leaf harness or CRT"},indent=2)+"\n")
def compile(stage,arch):
    import platform
    need(arch==platform.machine() and arch in ("aarch64","x86_64"),"wrong native host")
    start=Path(__file__).with_name("aarch64-entry.S") if arch=="aarch64" else stage/"generator/x64-entry.S"
    flags=["-O2","-ffreestanding","-fno-builtin","-fno-tree-loop-distribute-patterns","-fno-stack-protector","-fno-pic","-fno-pie","-fno-lto","-fno-optimize-sibling-calls","-ffunction-sections","-fdata-sections","-Wall","-Wextra","-Werror","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-nostdlib","-nostartfiles","-nodefaultlibs","-static","-no-pie","-Wl,--gc-sections,--build-id=none,-z,noexecstack,-e,_start","-I"+str(stage/"generator")]
    if arch=="aarch64":flags+=["-mno-outline-atomics"]
    common=[stage/n for n in ("memory.c","generated-writer.c","generated-lp64-stream.c","core.c")]
    commands=[]
    for k in KS:
        user=[stage/(k+"-"+f+".c") for f in FUN]
        for obs in (False,True):
            name=k+("-observe" if obs else "");output=stage/(name+".elf")
            extra=["-DRATTLE_TRACE=1",str(stage/"generator/trace.c")] if obs else []
            cmd=["cc",*flags,str(start),*map(str,common),*map(str,user),*extra,"-o",str(output)]
            subprocess.run(cmd,check=True);commands.append(cmd)
            need(not subprocess.check_output(["nm","--undefined-only",str(output)]),"not freestanding")
            elfinfo=subprocess.check_output(["readelf","-h","-l",str(output)]);need(b"INTERP" not in elfinfo,"unexpected CRT dynamic loader");(stage/(name+".elf.info")).write_bytes(elfinfo)
            for f,sym in (("main","rattle_lowered_main"),("route","original_route"),("checked_add","original_checked_add"),("checked_sub","original_checked_sub"),("entry","_start"),("report","rv64_linux_report"),("abort","rv64_linux_panic_abort")):
                (stage/(name+"."+f)).write_bytes(subprocess.check_output(["objdump","-d","--disassemble="+sym,str(output)]))
    control=Path(__file__).with_name("abi-probe.c")
    probe_sources=[str(control),str(stage/"addok-route.c"),str(stage/"addok-checked_add.c"),str(stage/"addok-checked_sub.c"),str(stage/"core.c")]
    if arch=="aarch64":
        probe_sources += [str(Path(__file__).with_name("abi-probe.S")),str(Path(__file__).with_name("probe-report.S"))]
    probe=["cc","-O2","-fno-lto","-fno-optimize-sibling-calls","-Wall","-Wextra","-Werror","-I"+str(stage/"generator"),*probe_sources,"-o",str(stage/"abi-probe.elf")]
    subprocess.run(probe,check=True);commands.append(probe)
    for f,sym in (("wrapper","route_width_probe"),("route","original_route"),("add","original_checked_add"),("sub","original_checked_sub")):
        (stage/("abi-probe."+f)).write_bytes(subprocess.check_output(["objdump","-d","--disassemble="+sym,str(stage/"abi-probe.elf")]))
    (stage/"compile-commands.json").write_text(json.dumps(commands,indent=2)+"\n")
if __name__=="__main__":
    stage=Path(sys.argv[1]);arch=sys.argv[2];build(stage,arch);compile(stage,arch)
