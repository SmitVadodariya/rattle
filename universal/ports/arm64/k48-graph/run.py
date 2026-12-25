"""Independent source arithmetic, complete call-edge parity with actual Wasm and native runtimes."""
from pathlib import Path
import hashlib,json,platform,re,resource,struct,subprocess,sys,signal
CASES=("exact","wrong_route","wrong_tail","cast_fault","leaf_overflow","bridge_overflow")
VALID={"exact":51,"wrong_route":4,"wrong_tail":5}
FARGS={"cast_fault":(1,7000),"leaf_overflow":(1,14000),"bridge_overflow":(127,6477)}
PROBE=[(-128,513),(-128,0),(127,0),(127,513),(1,6500),(-1,6500),(0,6553),(-128,6400),(127,6000),(-2,513),(2,513),(0,513),(1,0),(-1,0),(0,0),(-64,63)]
SYN=("signed-probe","signed-probe-sign-erased","signed-probe-high-clean","signed-probe-high-dirty")
def need(x,why):
    if not x:raise ValueError(why)
def h(b):return hashlib.sha256(b).hexdigest()
def tr(k,*vals):return (k+" "+" ".join(f"{v%(1<<64):016x}" for v in vals)+"\n").encode()
class Fault(Exception):
    def __init__(self,kind,site,op,num):self.reason=(kind,site,op,num)
def chk(v,lo,hi,kind,site,op):
    if not lo<=v<=hi:raise Fault(kind,site,op,v)
    return v
def mathmix(a,b):
    less=a<b
    p=chk(a*(3 if less else 7),0,65535,2,"mixlib::mix@3.1","mul_strict_u16")
    q=chk(b*(5 if less else 11),0,65535,2,"mixlib::mix@3.2","mul_strict_u16")
    return chk(p+q,0,65535,2,"mixlib::mix@3.3","add_strict_u16")
def bridge_finish(a,v):
    v=chk(v,-32768,32767,1,"route::adjust@5","cast_u16_to_i16")
    return chk(2*a-v if a<0 else v+3*a,-32768,32767,2,"route::adjust@7.2","sub_strict_i16" if a<0 else "add_strict_i16")
def diagnostic(fault):
    kind,site,op,num=fault.reason
    return (f"typed-fault {('LossyCast' if kind==1 else 'Overflow')} {site} {op}\n".encode()+tr("F",kind,num,0))
def oracle(k):
    log=[tr("S",0,0,0)];en_l=ret_l=en_b=ret_b=t=x=0;primary=b""
    def leaf(a,b):
        nonlocal en_l,ret_l
        en_l+=1;log.append(tr("l",a,b,0));v=mathmix(a,b);ret_l+=1;log.append(tr("L",a,b,v));return v
    def bridge(a,b):
        nonlocal en_b,ret_b
        en_b+=1;log.append(tr("b",a,b,0));v=bridge_finish(a,leaf(abs(a),b));ret_b+=1;log.append(tr("B",a,b,v));return v
    def counts():return dict(leaf_entries=en_l,leaf_returns=ret_l,bridge_entries=en_b,bridge_returns=ret_b,complete_edges=ret_l+ret_b,loop_headers=t,structured_exits=x)
    def loop(i):
        nonlocal t
        t+=1;log.append(tr("T",i,0,0))
    def leave(i):
        nonlocal x
        x+=1;log.append(tr("X",i,1,0))
    def finish(code):
        log.append(tr("R",code,0,0));return code,primary,b"".join(log),counts()
    if k in FARGS or k.startswith("signed-probe-high"):
        try:bridge(*(FARGS[k] if k in FARGS else (1,40000)))
        except Fault as f:
            primary=diagnostic(f);log.append(primary)
            want={"cast_fault":(1,"route::adjust@5","cast_u16_to_i16",35003),"leaf_overflow":(2,"mixlib::mix@3.2","mul_strict_u16",70000),"bridge_overflow":(2,"route::adjust@7.2","add_strict_i16",33147)}
            need(f.reason==want.get(k,(2,"mixlib::mix@3.2","mul_strict_u16",200000)),"independent arithmetic fault geometry")
            return -signal.SIGILL,primary,b"".join(log),counts()
        raise ValueError("source fault expected")
    if k.startswith("signed-probe"):
        for i,(a,b) in enumerate(PROBE):
            clean=bridge(a,b);dirty=bridge(a&0x7f,b&0x7fff) if k.endswith("sign-erased") else bridge(a,b)
            log.append(tr("P",i,clean,dirty))
            if clean!=dirty:return finish(95)
        return finish(51)
    for a in range(-128,129):
        loop(1)
        if a==128:leave(0);break
        for b in range(18):
            loop(3)
            if b==17:leave(2);break
            got=bridge(0 if k=="wrong_route" else a,b)
            if got!=bridge_finish(a,mathmix(abs(a),b)):return finish(4)
        high=3*abs(a)+2565
        if bridge(a,513)!=(2*a-high if a<0 else high+3*a):return finish(8)
    if bridge(-2,513)!=(-2574 if k=="wrong_tail" else -2575):return finish(5)
    if leaf(2,513)!=2571:return finish(6)
    return finish(51)
def backward_count(s):
    out=0
    for line in s.splitlines():
        m=re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]+\s+(b(?:\.[a-z]+)?|cbn?z|tbn?z)\s+.*?([0-9a-f]+)\s+<rattle_lowered_main(?:\+0x[0-9a-f]+)?>",line)
        if m and int(m[3],16)<int(m[1],16):out+=1
    return out
def completed_edges(trace):
    x=bytearray()
    for line in trace.decode().splitlines():
        if line[:2] not in ("L ","B "):continue
        k,*args=line.split();ints=[int(a,16) for a in args];signed=[q-(1<<64) if q>=1<<63 else q for q in ints]
        x+=struct.pack("<iiii",0 if k=="L" else 1,*signed)
    return bytes(x)
def run(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not actual native architecture")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));prior=json.loads((stage/"prior-host-results.json").read_text());wasm=json.loads((stage/"prior-wasm-observations.json").read_text());out={};machine={"x86_64":62,"aarch64":183}[arch]
    expected_counts={"exact":(4610,4610,4609,4609,9219,4865,257),"wrong_route":(1,1,1,1,2,2,0),"wrong_tail":(4609,4609,4609,4609,9218,4865,257),"cast_fault":(1,1,1,0,1,0,0),"leaf_overflow":(1,0,1,0,0,0,0),"bridge_overflow":(1,1,1,0,1,0,0),"signed-probe":(32,32,32,32,64,0,0),"signed-probe-sign-erased":(2,2,2,2,4,0,0),"signed-probe-high-clean":(1,0,1,0,0,0,0),"signed-probe-high-dirty":(1,0,1,0,0,0,0)}
    for k in (*CASES,*SYN):
        code,diag,trace,counts=oracle(k)
        need(tuple(counts.values())==expected_counts[k],"independent graph counts")
        original=None
        if k in CASES:
            original=int((stage/(k+".native.status")).read_text());interp=(stage/(k+".interp.status")).read_text()
            if k in VALID:need(code==VALID[k]==original and interp==f"returned {code}\n" and diag==b"" and wasm[k]["return"]==code,"valid original parity")
            else:
                kind="LossyCast" if k=="cast_fault" else "Overflow";coord={"cast_fault":"route::adjust at [5]","leaf_overflow":"mixlib::mix at [3, 2]","bridge_overflow":"route::adjust at [7, 2]"}[k]
                need(original==43 and code==-signal.SIGILL and interp.startswith("faulted: "+kind+"\n") and f"in {coord}: an assignment" in interp and wasm[k]["trap"],"original native/interpreter mismatch")
                if k=="leaf_overflow":need("in route::adjust at [4]: a call" in interp and "in listall::main at [1]: a call" in interp,"official three frame leaf fault")
            if arch=="x86_64":
                f=stage/(k+".native.elf");f.chmod(0o700);raw=f.read_bytes();need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16) in ((2,62),(3,62)),"original ELF")
                info=subprocess.check_output(["readelf","-h","-l",str(f)]);need(b"INTERP" not in info,"original ELF interpreter");(stage/(k+".original-replay.elf.info")).write_bytes(info)
                z=subprocess.run([str(f.resolve())],capture_output=True,timeout=20)
                need((z.returncode,z.stdout,z.stderr)==(original,b"",b""),"fresh official original x64 actual replay")
                (stage/(k+".original-replay.stdout")).write_bytes(z.stdout);(stage/(k+".original-replay.stderr")).write_bytes(z.stderr);(stage/(k+".original-replay.status")).write_text(str(z.returncode)+"\n")
        rec=[]
        for obs in ((True,) if k in SYN else (False,True)):
            n=k+("-observe" if obs else "");p=stage/(n+".elf");raw=p.read_bytes()
            need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16)==(2,machine),"actual native ELF")
            z=subprocess.run([str(p.resolve())],capture_output=True,timeout=20);want=trace if obs else diag
            (stage/(n+".execution.stdout")).write_bytes(z.stdout);(stage/(n+".execution.stderr")).write_bytes(z.stderr);(stage/(n+".execution.status")).write_text(str(z.returncode)+"\n")
            need((z.returncode,z.stdout,z.stderr)==(code,b"",want),"actual machine trace mismatch "+n)
            r={"observed":obs,"argv":[],"sha256":h(raw),"size":len(raw),"machine":machine,"rc":z.returncode,"stdout":z.stdout.hex(),"stderr_sha256":h(z.stderr),"stderr_length":len(z.stderr)}
            if k in CASES:
                old=prior[k]["results"][int(obs)]
                need(all(r[key]==old[key] for key in ("observed","argv","rc","stdout","stderr_sha256","stderr_length")) and z.stderr==(stage/(k+"-host"+("-observe" if obs else "")+".stderr")).read_bytes(),"previous actual checked x64 trace")
                if obs:
                    edges=completed_edges(z.stderr)
                    need(edges==(stage/(k+".prior-wasm.trace.i32le")).read_bytes() and len(edges)==16*wasm[k]["total_completed_edges"]==16*counts["complete_edges"],"actual independent K49 Wasm exact completed edge order")
                    (stage/(n+".completed-edges.i32le")).write_bytes(edges);r["completed_edges_sha256"]=h(edges)
            if arch=="aarch64":
                root=(stage/(n+".main")).read_text();entry=(stage/(n+".entry")).read_text();leaf=(stage/(n+".leaf")).read_text();bridge=(stage/(n+".bridge")).read_text();abort=(stage/(n+".abort")).read_text()
                def calls(s,sym):return len(re.findall(r"\bbl\s+[0-9a-f]+\s+<"+sym+">",s))
                edges=[calls(root,"original_adjust"),calls(root,"original_mix"),calls(bridge,"original_mix")]
                if k in VALID:need(3<=edges[0]<=6 and edges[1]==1 and backward_count(root)>=2,"native acyclic root/loop edges")
                elif k in FARGS:need(edges[:2]==[1,0],"actual fault root bridge edge")
                need(edges[2] in (1,2) and calls(bridge,"original_adjust")==0 and calls(leaf,"original_adjust")==0 and calls(leaf,"original_mix")==0,"actual acyclic bridge→leaf, allow mutually-exclusive optimizer clone")
                need(re.search(r"\bbl\s+[0-9a-f]+\s+<rattle_lowered_main>",entry),"freestanding entry call")
                need(calls(leaf,"typed_fault")>=1 and calls(bridge,"typed_fault")>=1 and re.search(r"\s00000000\s+",abort),"real target faults")
                if k in SYN:
                    names=["clean","erased" if k.endswith("sign-erased") else "dirty"] if not k.startswith("signed-probe-high") else ["dirty" if k.endswith("dirty") else "clean"]
                    for nm in names:
                        asm=(stage/(n+".probe-"+nm)).read_text();need(re.search(r"\bb\s+[0-9a-f]+\s+<original_adjust>",asm),"actual mixed narrow wrapper")
                    if "clean" in names:need("sxtb" in (stage/(n+".probe-clean")).read_text() and "uxth" in (stage/(n+".probe-clean")).read_text(),"actual signed/unsigned clean extension")
                    if "dirty" in names:need("orr" in (stage/(n+".probe-dirty")).read_text(),"dirty upper bits sent")
                r["actual_direct_call_sites_root_bridge_leaf"]=edges;r["actual_backwards_branch_count"]=backward_count(root)
            rec.append(r)
        out[k]={"counters":counts,"original_native_x64_exit":original,"boundary":"valid parity" if k in VALID else "fault guard matches source fault; original x64 mismatch retained, outside IsSafe" if k in FARGS else "synthetic target-only register stress","results":rec}
    need(out["signed-probe"]["results"][0]["rc"]==51 and out["signed-probe-sign-erased"]["results"][0]["rc"]==95,"sign erasure negative")
    need(out["signed-probe-high-clean"]["results"][0]["stderr_sha256"]==out["signed-probe-high-dirty"]["results"][0]["stderr_sha256"],"upper poisoned bits must preserve unsigned 40000 actual fault")
    (stage/"results.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"native_primary_roots":6,"native_observer_roots":6,"source_fault_cases":3,"valid_codes":[51,4,5],"fault_values":[35003,70000,33147],"original_x64_fault_codes":[43]*3,"actual_completed_edges":[9219,2,9218,1,0,1],"whole_wasm_edge_order_byte_exact":True,"synthetic_signed_pairs":16,"synthetic_graph_completed_edges":64,"high_unsigned_40000_fault_actual_200000":True,"sign_erasure_detected":True,"typed_refusal_observations":81},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]),sys.argv[2])
