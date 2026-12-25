"""Re-derive two genuine checked-subtraction leaves AND typed source roots.
Original producer nested ZIP, source code and x64 ELF provide exact provenance.
No target RV64 binary or expected outcome is passed to an emitter.
"""
import hashlib,importlib,json,re,stat,struct,subprocess,sys,zipfile,io
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[4]
D=ROOT/"universal/evidence/rv64-checked-subtraction-20261226"
O=ROOT/"universal/evidence/rv64-native-panic-20261225"
CSHA="36ef6cc6d12643579ae0b7e70c70763a70100b99cacdbeef948d0ec32200798e"
OSHA="42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a"
PSHA="e4e753d8dd04bda01d889d4ba121963ce84dd4fb6b1e53bd74c5219b2acc255a"
def h(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)
def archive(data,sha,count,manifest=None,prefix=""):
    need(h(data)==sha,"archive hash mismatch")
    z=zipfile.ZipFile(io.BytesIO(data));names=z.namelist()
    need(len(names)==len(set(names))==count and z.testzip() is None,"invalid archive")
    for i in z.infolist():
        p=PurePosixPath(i.filename)
        need(not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(i.external_attr>>16),"unsafe member")
    if manifest:
        rows={}
        for line in z.read(manifest).decode().splitlines():
            digest,n=line.split("  ",1);need(n.startswith(prefix),"manifest prefix");n=n[len(prefix):]
            need(n not in rows and h(z.read(n))==digest,"manifest mismatch "+n);rows[n]=digest
        need(set(names)==set(rows)|{manifest},"manifest incomplete")
    return z
def original_file(raw,k,dis):
    name=f"build/capsule/subtract-{k}.rt".encode()
    blob=bytes([len(name)])+name+bytes(255-len(name));off=raw.find(blob)
    need(off>=0 and raw.find(blob,off+1)<0 and raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==62,"unique original x64 File")
    phoff=struct.unpack_from("<Q",raw,32)[0];ents,count=struct.unpack_from("<HH",raw,54)
    va=[]
    for j in range(count):
        typ,flags,po,pv,_,size,_,_=struct.unpack_from("<IIQQQQQQ",raw,phoff+j*ents)
        if typ==1 and flags==4 and po<=off and off+256<=po+size:va.append(pv+off-po)
    need(len(va)==1,"File must be unique readonly PT_LOAD")
    need(re.search(r"\blea\w*\s+[^\n]*\(%rip\)[^\n]*#\s*"+format(va[0],"x")+r"\b",dis) and "core::panicking::failed_operator_at>" in dis,"original x64 File and panic address not referenced")
    return list(struct.unpack("<32Q",blob))
def root_emit(rows,k):
    head={"wire":"rattle.typed-mir","version":5,"target":"rv64-linux-lp64d","pointer_bits":64,"byte_order":"little","kind":"function","name":"sub_fixture::main","item_id":"17542453823440335610","result":"u8","locals":13,"parameters":0,"inert_terms":[]}
    need(rows[0]==head and rows[1:14]==[{"local":x} for x in "u8 unit u8 bool u64 nonnull nonnull uword u32 unit raw_pointer nonnull nonnull".split()],"unrecognized typed root")
    def con(t,n):return {"const":{"type":t,"bits":str(n)}}
    def call(d,c,args):return {"op":"direct_call","dst":d,"callee":c,"args":args,"generic_args":[]}
    a,b=0x8000000000000012,0x8000000000000011 if k=="ok" else 0x8000000000000013
    expected=[call(1,"18098866507862808553",[con("unit",0)]),{"op":"block"},
     call(4,"2836822290246486373",[con("u64",a),con("u64",b)]),
     {"op":"assign","dst":3,"value":{"op":"eq","type":"u64","lhs":{"copy":4},"rhs":con("u64",1)}},
     {"op":"cond","test":{"copy":3}},
     {"op":"assign","dst":2,"value":{"op":"operand","value":con("u8",67)}},
     {"op":"else"},
     {"op":"assign","dst":2,"value":{"op":"operand","value":con("u8",94)}},
     {"op":"end_cond"},{"op":"end_block"},call(0,"7110896757933255108",[{"copy":2}]),
     {"op":"return","value":{"copy":0}},{"complete":9}]
    need(rows[14:]==expected,"unrecognized real root body or call/lifecycle")
    call_a,call_b=[int(x["const"]["bits"]) for x in rows[16]["args"]]
    compare=int(rows[17]["value"]["rhs"]["const"]["bits"])
    yes=int(rows[19]["value"]["value"]["const"]["bits"]);no=int(rows[21]["value"]["value"]["const"]["bits"])
    return f"""#include <stdint.h>
extern uint64_t typed_subtract(uint64_t,uint64_t);
extern void rv64_stream_start(void);
extern uint32_t rv64_stream_leave(uint32_t);
extern uint64_t rv64_stream_state(void);
__attribute__((noinline,noclone)) uint8_t rattle_sub_root(void){{
    rv64_stream_start();
    if(rv64_stream_state()!=(UINT64_C(1)<<48)) __builtin_trap();
    uint64_t result=typed_subtract(UINT64_C({call_a}),UINT64_C({call_b}));
    uint8_t ret=result==UINT64_C({compare})?{yes}:{no};
    uint8_t done=(uint8_t)rv64_stream_leave(ret);
    if(rv64_stream_state()!=0) __builtin_trap();
    return done;
}}
"""
def main(stage,arch):
    import copy
    stage.mkdir(parents=True,exist_ok=False)
    c=archive((D/"sub-cross.zip").read_bytes(),CSHA,55,"manifest","./")
    old=archive((O/"cross-exact.zip").read_bytes(),OSHA,146,"input.sha256")
    typed=archive(c.read("typed.zip"),PSHA,48)
    vendor=stage/"generator"; vendor.mkdir()
    for n in ("emit.py","materialize.py","entry.c","pins.json","build.py","validate.py"):
        (vendor/n).write_bytes(c.read("src/rv64-sub-run/"+n))
    for n in ("verify_oracles.py","lower_core.py"):
        (vendor/n).write_bytes(c.read("src/rv64-width-panic/"+n))
        # Same verified generic panic-source formatter revision as earlier ARM64.
        need((vendor/n).read_bytes()==(O/"source/rv64-width-panic"/n).read_bytes(),"prior core generator source drift")
    sys.path.insert(0,str(vendor))
    emit=importlib.import_module("emit");core=importlib.import_module("lower_core");v=importlib.import_module("verify_oracles")
    for n in ("panicking-link.rt","panicking.rt","core-panic-typed.txt","core-mir.sha256","process.rt"):
        need(c.read(n)==old.read(n),"upstream core source/typed receipt divergence");(stage/n).write_bytes(old.read(n))
    v.valid_typed_panic_core(stage)
    first,_,marker,close,tail,_=v.literals(stage)
    fn=re.search(r"const fn failure\(reason: u8\).*?^\}",(stage/"panicking.rt").read_text(),re.M|re.S)
    found=re.findall(r'^        1 => "([^"]+)",',fn[0],re.M);need(len(found)==1,"checked-subtraction reason")
    data={"first":first,"marker":marker,"close_text":close,"tail_text":tail,"sub_overflow":found[0].encode("ascii")}
    lits="\n".join("static const uint8_t "+k+"[]={"+",".join(map(str,x))+"};" for k,x in data.items())
    need(core.template.count("if(reason!=0")==1,"unrecognized source-bound panic template")
    (stage/"core.c").write_text(core.template.replace("if(reason!=0","if(reason!=1").replace("add_overflow","sub_overflow").replace("failure(0)","failure(1)").replace("@@LITERALS@@",lits))
    need((stage/"core.c").read_bytes()==c.read("core.c"),"regenerated reporter differs")
    for n in ("generated-lp64-stream.c","generated-writer.c"):(stage/n).write_bytes(old.read(n))
    for n in ("authentic-enter.txt","authentic-leave.txt"):(stage/n).write_bytes(old.read(n))
    results={}
    for k in ("ok","under"):
        for suffix in (".rt",".mir","-native.elf","-native.stdout","-native.stderr","-native.status","-interpreter-result.txt","-subtract.jsonl","-main.jsonl"):
            n=k+suffix;need(typed.read(n)==c.read(n),"producer evidence differs "+n);(stage/n).write_bytes(typed.read(n))
        dis=c.read(k+"-x64-disassembly.txt").decode()
        if arch=="x86_64":
            # Fresh native objdump reads original ELF (no execution required).
            fresh=subprocess.check_output(["objdump","-d","--disassemble=sub_fixture::subtract",str(stage/(k+"-native.elf"))],text=True)
            (stage/(k+"-fresh-x64-disassembly.txt")).write_text(fresh)
            w=original_file(typed.read(k+"-native.elf"),k,fresh)
            need(w==original_file(typed.read(k+"-native.elf"),k,dis),"old/new file locator differs")
        else:w=original_file(typed.read(k+"-native.elf"),k,dis)
        (stage/(k+"-x64-disassembly.txt")).write_text(dis)
        need(w==json.loads(c.read(k+"-static.json")),"prior File words differ")
        (stage/(k+"-static.json")).write_text(json.dumps(w)+"\n")
        p=emit.rows(typed.read(k+"-subtract.jsonl"));s=typed.read(k+".rt")
        leaf=emit.emit(p,w,s);need(leaf.encode()==c.read(k+"-sub.c"),"regenerated source leaf differs")
        (stage/(k+"-sub.c")).write_text(leaf)
        root=emit.rows(typed.read(k+"-main.jsonl"));(stage/(k+"-root.c")).write_text(root_emit(root,k))
        count=emit.negatives(p,w,s)
        root_reject=0
        for index,key,change in [(16,"args",[]),(17,"dst",4),(19,"dst",0),(24,"callee","2836822290246486373")]:
            bad=copy.deepcopy(root);bad[index][key]=change
            try:root_emit(bad,k)
            except ValueError:root_reject+=1
            else:raise ValueError("bad root accepted")
        results[k]={"leaf_mutations_refused":count,"root_mutations_refused":root_reject,"source":h(s),"typed_root":h(typed.read(k+"-main.jsonl")),"typed_leaf":h(typed.read(k+"-subtract.jsonl")),"lowered_root":h((stage/(k+"-root.c")).read_bytes()),"lowered_leaf":h(leaf.encode())}
    (stage/"refusals.json").write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
    (stage/"prior-x64-results.json").write_bytes(c.read("sub-host.json"))
    (stage/"source-receipt.json").write_text(json.dumps({"original_producer_archive":PSHA,"cross_archive":CSHA,"original_core_archive":OSHA,"producer_members":48,"cross_manifest_count":54,"typed_and_oracle_inputs":18,"root_source":"actual packed root; exact call, compare, branch, approved generic enter/leave","target_transport":"original RV64-LP64D typed header, bounded LP64 native ARM64 adaptation; no RV machine code"},indent=2)+"\n")
if __name__=="__main__":main(Path(sys.argv[1]),sys.argv[2])
