"""Native AArch64 lowering of one isolated compiler-derived, lifetime-checked two-call body.
No Wasm IR, archived assembly, or precompiled target binary is used.
"""
import copy, importlib.util, io, json, struct, sys, zipfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
K=ROOT/"universal/research"
s=importlib.util.spec_from_file_location("k38_source_admission",K/"k38/build.py")
k=importlib.util.module_from_spec(s);s.loader.exec_module(k)
def h(b):return sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def j(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
def encode(rows):return b"\n".join(json.dumps(x).encode() for x in rows)
def get_inputs():
    # Use K37's original compiler receipt and K33's original inventory, not
    # the previous WebAssembly target model/geometry or its generated code.
    z,trace,proof=k.native_receipt(K/"k37/evidence/native.zip")
    from base64 import b64decode
    data=b64decode((K/"archive/k33/packed-inventory.zip.b64").read_bytes())
    need(h(data)=="ce0d5810c04d5fa05a5e8132fb9854d2507402d25463f176639559c171729ef3","typed inventory pin")
    iz=zipfile.ZipFile(io.BytesIO(data));need(iz.testzip() is None,"typed inventory CRC")
    p=iz.read("mismatch-caller-lent.jsonl");q=iz.read("mismatch-caller-change.jsonl")
    need(h(p)==k.CALL_PACKET and h(q)==k.LEAF_PACKET,"source packet pin")
    need(json.loads(iz.read("summary.json"))["inputs"]["mismatch-caller"]==h(z.read("variants.mir"))==k.MIR,"packed MIR binding")
    packet=k.verify_caller(p,trace);literal,_=k.k36.pure_leaf(q)
    need(literal==1,"original callee")
    return z,trace,proof,p,q,packet
def lower(p,q,trace,observer=False):
    caller=k.verify_caller(p,trace);literal,_=k.k36.pure_leaf(q)
    # Restricted, explicit C-facing private ABI: little-endian tag byte then
    # payload. Native C and an independently compiled ABI echo measure it.
    name="observed_target" if observer else "plain_target";leaf=name+"_change"
    a=[".text",".balign 4",".global "+name,".type "+name+",%function",name+":",
       "stp x29, x30, [sp, #-48]!","mov x29, sp"]
    if observer:a.append("str x1, [sp,#24]")
    cells={};addresses={};slots={};ret=False;n=0
    for row in (x for x in caller if "op" in x):
        op=row["op"]
        if op=="storage":
            cells[row["dst"]]=16
        elif op=="store":
            need(row["value"]=={"copy":0},"not by-value input")
            a.append("strh w0, [sp,#%d]"%cells[row["place"]["local"]])
        elif op=="assign":
            v=row["value"];offs=cells[v["place"]["local"]]
            if v["op"]=="address_of":addresses[row["dst"]]=offs
            elif v["op"]=="load":slots[row["dst"]]=offs
            else:raise ValueError("unsupported assignment")
        elif op=="direct_call":
            offset=addresses[row["args"][0]["copy"]]
            a.append("add x0, sp, #%d"%offset)
            if observer:a.append("ldr x1, [sp,#24]")
            a.append("bl "+leaf);n+=1
        elif op=="return":
            a+=["ldrh w0, [sp,#%d]"%slots[row["value"]["copy"]],"ldp x29, x30, [sp],#48","ret"];ret=True
        elif op=="end_storage":need(ret,"premature lexical region close")
        else:raise ValueError("unsupported statement")
    need(ret and n==2,"wrong lowered call count")
    a+=[".size "+name+",.-"+name,".hidden "+leaf,".type "+leaf+",%function",leaf+":"]
    if observer:
        a+=["ldr x2,[x1]","cmp x2,#2","b.hs .Lbad_trace","add x3,x1,#8","str x0,[x3,x2,lsl #3]",
            "ldrh w4,[x0]","add x3,x1,#24","strh w4,[x3,x2,lsl #1]","add x2,x2,#1","str x2,[x1]"]
    a+=["mov w2,#%d"%(1|(literal<<8)),"strh w2,[x0]","mov w0,#0","ret"]
    if observer:a+=[".Lbad_trace:","brk #0"]
    a+=[".size "+leaf+",.-"+leaf,'.section .note.GNU-stack,"",%progbits']
    return "\n".join(a)+"\n"
def main(out):
    out.mkdir(parents=True,exist_ok=False)
    z,trace,proof,p,q,caller=get_inputs()
    for n,d in [("source.rt",z.read("variants.rt")),("source.mir",z.read("variants.mir")),("lent.jsonl",p),("change.jsonl",q),("moments.jsonl",z.read("dual-loans.jsonl")),("native-oracle.tsv",z.read("summary.tsv"))]:(out/n).write_bytes(d)
    j(out/"source-proof.json",proof)
    for name,obs in (("plain",False),("observed",True)):(out/(name+".S")).write_text(lower(p,q,trace,obs))
    def negative(name,p,q,t):
        try:lower(p,q,t)
        except ValueError as e:return name+": "+str(e)
        raise ValueError("negative accepted "+name)
    bad=copy.deepcopy(caller);next(r for r in bad if r.get("op")=="direct_call")["args"]=[{"copy":5}]
    wrong_leaf=k.rows(q);next(r for r in wrong_leaf if r.get("op")=="store")["place"]["local"]=1
    overlap=copy.deepcopy(trace);next(r for r in overlap if r["kind"]=="loan-moment" and r["loan"]==0 and r["p"]==8 and r["phase"]==1)["live_holders"]=1
    missing=copy.deepcopy(caller);missing.remove(next(r for r in missing if r.get("op")=="direct_call"))
    j(out/"admission-rejections.json",[negative("wrong first argument",encode(bad),q,trace),negative("missing call",encode(missing),q,trace),negative("wrong leaf store",p,encode(wrong_leaf),trace),negative("overlapping source lifetimes",p,q,overlap)])
    j(out/"pins.json",{"source_sha256":h(z.read("variants.rt")),"MIR_sha256":h(z.read("variants.mir")),"caller_packet":h(p),"callee_packet":h(q),"source_proof_zip":k.ZIP,"abi":"private AArch64 little-endian Linux LP64/AAPCS64 only"})
if __name__=="__main__":main(Path(sys.argv[1]))
