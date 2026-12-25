"""K38: lower exactly the now independently admitted two-call source body.
Consumes the real typed packet, never an edited WAT or archived binary.
"""
import hashlib,importlib.util,json,sys,struct,zipfile
from pathlib import Path,PurePosixPath
R=Path(__file__).resolve().parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
k34=module("k34_lower",R.parent/"k34/lower.py")
k36=module("k36_leaf",R.parent/"k36/build.py")
k37=module("k37_source",R.parent/"k37/check.py")
CALLER="1549270813374433682";CALLEE="15483147634422997013";OPTION="17723169604853152851"
SRC="4656d2768f6c5ca38033e2bca36ba49f1b4cc44fefb1661833bb27b6d8214dbb"
MIR="1f61c580aea0ef950e5a54f957decb36c9c5d97922d5bb5f4d97b02495d254be"
ZIP="7447cd30072b14755b3e4b9c1a2658a14c41bc639b88764309842b0ce837f32b"
CALL_PACKET="6360b156f6bd51c670a3ea4666d12db95f99cbc94966274844983bd17ef98a8d"
LEAF_PACKET="95c13d31a0c8f483f2f8889657510ad432736a74cdabaa9dc5e1c1e83e749ab7"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def rows(b): return [json.loads(l) for l in b.splitlines()]
def must_refuse(f,label):
    try:f()
    except ValueError as e:return str(e)
    raise ValueError("accepted negative control "+label)
def native_receipt(path):
    b=path.read_bytes();need((len(b),sha(b))==(43655,ZIP),"wrong original native source proof archive")
    z=zipfile.ZipFile(path);need(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"bad native ZIP")
    for name in z.namelist():
        p=PurePosixPath(name);need(not p.is_absolute() and ".." not in p.parts,"bad member")
    need(sha(z.read("variants.rt"))==SRC and sha(z.read("variants.mir"))==MIR,"different prior source or actual MIR")
    need(z.read("dual-loans.status")==b"0\n" and not z.read("dual-loans.stderr"),"source observer failed")
    trace=rows(z.read("dual-loans.jsonl"));proof=k37.gate(trace);proof["rejected_receipt_mutations"]=k37.negatives(trace)
    need(proof==json.loads(z.read("dual-loans-verified.json")) and proof["no_overlap"] and proof["target_borrow_authorized"] is False,"wrong official source moment receipt")
    need(z.read("summary.tsv")==b"exact\t27\treturned 27\nwrong\t2\treturned 2\n","wrong native/interpreter statuses")
    need(z.read("exact.rt")== (R.parent/"k37/all.rt").read_bytes(),"different exhaustive native driver")
    for line in z.read("inputs.sha256").decode().splitlines():
        h,n=line.split("  ",1);need(sha(z.read(PurePosixPath(n).name))==h,"native input manifest")
    for label,rc,line in zip(("exact","wrong"),(27,2),z.read("executable.sha256").decode().splitlines()):
        elf=z.read(label+".native.elf")
        need(sha(elf)==line.split()[0] and elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",elf,18)[0]==62,"genuine x86-64 ELF")
        need(z.read(label+".native.status")==f"{rc}\n".encode() and z.read(label+".interp.status")==f"returned {rc}\n".encode(),"native/interpreter oracle")
        need(all(not z.read(label+"."+suffix) for suffix in ("native.out","native.err","interp.out","interp.err")),"native/interpreter streams")
    return z,trace,proof
def verify_caller(packet,trace):
    p=rows(packet);h=p[0]
    need(h=={"kind":"source-only","name":"variants::lent","item":CALLER,"variables":14,"terms":2,
             "result":{"term":1},"target_authorized":False},"not exact typed caller identity")
    need(p[1:4]==[{"formal":{"term":1}},{"term":{"type":"u8"}},{"term":{"named":OPTION,"args":[0]}}],"wrong Option type")
    need(len(p[4:18])==14 and all(set(x)=={"local"} for x in p[4:18]),"local geometry")
    place={"local":1,"type":{"term":1},"project":[]}
    expected=[
      {"op":"storage","dst":1,"type":{"term":1}},
      {"op":"store","place":place,"value":{"copy":0}},
      {"op":"assign","dst":3,"value":{"op":"address_of","place":place}},
      {"op":"direct_call","dst":4,"callee":CALLEE,"args":[{"copy":3}],"generic_args":[]},
      {"op":"assign","dst":5,"value":{"op":"address_of","place":place}},
      {"op":"direct_call","dst":6,"callee":CALLEE,"args":[{"copy":5}],"generic_args":[]},
      {"op":"assign","dst":2,"value":{"op":"load","place":place}},
      {"op":"return","value":{"copy":2}},
      {"op":"end_storage"},
      {"complete":8}]
    need(p[18:]==expected,"not the same closed private-cell sequential typed body")
    actual=[(x["args"][0]["copy"],x["dst"]) for x in p if x.get("op")=="direct_call"]
    verified=k37.gate(trace)
    bound=[(x["packed_argument"],x["packed_destination"]) for x in trace if x["kind"]=="emitted-at-point"]
    need(actual==bound==[(3,4),(5,6)] and verified["no_overlap"] is True,"target calls differ from official proven source moments")
    return p
def lower(pkt,leaf,observer):
    def func(name,items):
        h=items[0];n=h["variables"]
        def local(i):
            need(type(i) is int and 0<=i<=n,"local index")
            return "$l"+str(i)
        def operand(x):
            if set(x)=={"copy"}:return "local.get "+local(x["copy"])
            need(set(x)=={"const"},"unsupported operand")
            c=x["const"];need((c["type"]=="unit" and c["bits"]==0) or
                 (c["type"]=="u8" and type(c["bits"]) is int and 0<=c["bits"]<=255),"not u8 or unit")
            return "i32.const "+str(c["bits"])
        def place(x):
            need(x["project"]==[] and x["type"]=={"term":1},"projected/foreign address")
            return "local.get "+local(x["local"])
        def value(v):
            if v["op"]=="address_of":return place(v["place"])
            if v["op"]=="load":return place(v["place"])+" call $load_option"
            if v["op"]=="construct":
                need(v["type"]=={"term":1} and v["variant"]==1 and len(v["args"])==1,"variant")
                return operand(v["args"][0])+" i32.const 1 i32.add"
            raise ValueError("unsupported rvalue")
        ops=[];scope=False;count=0
        if name=="change" and observer:ops.append("global.get $calls i32.const 1 i32.add global.set $calls")
        for row in (x for x in items if "op" in x):
            op=row["op"]
            if op=="storage":
                need(name=="lent" and not scope and row["dst"]==1 and row["type"]=={"term":1},"storage")
                scope=True;ops.append("i32.const 64 local.set "+local(row["dst"]))
            elif op=="end_storage":
                need(scope,"scope ending");scope=False
            elif op=="store":ops.append(place(row["place"])+" "+operand(row["value"])+" call $store_option")
            elif op=="assign":ops.append(value(row["value"])+" local.set "+local(row["dst"]))
            elif op=="direct_call":
                need(name=="lent" and scope and row["callee"]==CALLEE and row["generic_args"]==[] and len(row["args"])==1,"direct call outside source admission")
                count+=1;ops.append(operand(row["args"][0])+" call $change local.set "+local(row["dst"]))
            elif op=="return":ops.append(operand(row["value"])+" return")
            else:raise ValueError("unsupported statement")
        need(not scope and count==(2 if name=="lent" else 0),"unfinished scope/call count")
        decl=" ".join("(local "+local(i)+" i32)" for i in range(1,n+1))
        return "(func $"+name+" (param $l0 i32) (result i32) "+decl+"\n  "+"\n  ".join(ops)+"\n  unreachable)"
    gl="(global $calls (mut i32) (i32.const 0))\n" if observer else ""
    reset="i32.const 0 global.set $calls " if observer else ""
    observe='(func (export "observed_calls") (result i32) global.get $calls)\n' if observer else ""
    # Private Wasm geometry derives from K34's separately checked 2-byte Option
    # layout. Only this sealed non-reentrant cell, with no imports, is admitted.
    return """(module
 (memory 1 1)
 """+gl+"""(func $store_option (param $a i32) (param $v i32)
  local.get $a local.get $v i32.eqz i32.eqz i32.store8
  local.get $v if local.get $a local.get $v i32.const 1 i32.sub i32.store8 offset=1 end)
 (func $load_option (param $a i32) (result i32)
  local.get $a i32.load8_u if (result i32) local.get $a i32.load8_u offset=1 i32.const 1 i32.add else i32.const 0 end)
 """+func("change",leaf)+"\n "+func("lent",pkt)+"""
 (func $adapter (export "lent") (param $val i32) (result i32)
  local.get $val i32.const 256 i32.gt_u if unreachable end
  """+reset+"""local.get $val call $lent)
 """+observe+")\n"
def main(out):
    out.mkdir(parents=True,exist_ok=False)
    z,trace,proof=native_receipt(R.parent/"k37/evidence/native.zip")
    inventory,known=k34.inputs()
    meta=json.loads(inventory.read("summary.json"));need(meta["inputs"]["mismatch-caller"]==MIR,"wrong original typed packet producer")
    p=inventory.read("mismatch-caller-lent.jsonl");q=inventory.read("mismatch-caller-change.jsonl")
    need(sha(p)==CALL_PACKET and sha(q)==LEAF_PACKET==known["change"],"wrong genuine caller or unchanged callee packet")
    need(k36.pure_leaf(q)[0]==1,"wrong proved pure leaf")
    caller=verify_caller(p,trace);leaf=rows(q)
    # Held-back and changed-packet controls, all negative only.
    invalid=json.loads(json.dumps(caller));next(x for x in invalid if x.get("op")=="direct_call")["args"]=[{"copy":5}]
    encode=lambda a:b"\n".join(json.dumps(x).encode() for x in a)
    bad_trace=json.loads(json.dumps(trace))
    target=next(x for x in bad_trace if x["kind"]=="loan-moment" and x["loan"]==0 and x["p"]==8 and x["phase"]==1)
    target["live_holders"]=1
    controls={"real_one_call_wrong_scope":must_refuse(lambda:verify_caller(inventory.read("variants-lent.jsonl"),trace),"one-call"),
              "wrong_first_source_operand":must_refuse(lambda:verify_caller(encode(invalid),trace),"wrong operand"),
              "synthetic_overlapping_lifetime":must_refuse(lambda:verify_caller(p,bad_trace),"overlap")}
    for name,body in (("dual",False),("observer",True)):
        text=lower(caller,leaf,body)
        need(text.count("call $change")==2,"exact two direct target calls")
        (out/(name+".wat")).write_text(text)
    (out/"variants.rt").write_bytes(z.read("variants.rt"))
    (out/"variants.mir").write_bytes(z.read("variants.mir"))
    (out/"lent.jsonl").write_bytes(p);(out/"change.jsonl").write_bytes(q)
    (out/"dual-loans.jsonl").write_bytes(z.read("dual-loans.jsonl"))
    (out/"source-proof.json").write_text(json.dumps(proof,indent=2)+"\n")
    (out/"controls.json").write_text(json.dumps(controls,indent=2)+"\n")
    receipt={"source":SRC,"packed_mir":MIR,"caller_packet":CALL_PACKET,"callee_packet":LEAF_PACKET,
             "native_archive":ZIP,"target_call_count":2,"encoded_some":2,"observer_instrumentation_separate":True,
             "scope":"exact private non-reentrant two-call Option<u8> cell"}
    (out/"provenance.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt))
if __name__=="__main__":main(Path(sys.argv[1]))
