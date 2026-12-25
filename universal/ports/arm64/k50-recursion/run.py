"""Independent exact rank descent/unwind and completed K51 Wasm call-order replay."""
from pathlib import Path
import hashlib,json,platform,re,resource,struct,subprocess,sys,signal
CASES=("exact","wrong_first","wrong_tail","overflow_max","overflow_inner")
VALID={"exact":61,"wrong_first":4,"wrong_tail":8};FAULT_NATIVE={"overflow_max":41,"overflow_inner":43}
SYN=("same-rank","double-decrement","changed-bias","short-depth-cap")
def need(x,why):
    if not x:raise ValueError(why)
def h(b):return hashlib.sha256(b).hexdigest()
def tr(k,*vals):return (k+" "+" ".join(f"{v:016x}" for v in vals)+"\n").encode()
def oracle(k):
    trace=[tr("S",0,0,0)];en=se=re_=t=x=maxdep=fd=0;diag=b""
    def counts():return dict(entries=en,completed_self_edges=se,completed_root_edges=re_,completed_edges=se+re_,max_frames=maxdep,fault_depth=fd,loop_headers=t,structured_exits=x)
    if k in SYN:
        n,bias,limit=(255,32895,255) if k=="short-depth-cap" else (3,7,1)
        for d in range(1,limit+1):
            trace.append(tr("I",n-(d-1),bias,d));en+=1;maxdep=d
        return -signal.SIGTRAP,b"",b"".join(trace),counts()
    def sum_(n,b):
        nonlocal en,se,re_,maxdep,fd,diag
        need(0<=n<=255 and 0<=b<=65535,"source argument range")
        stack=list(range(n,-1,-1))
        en+=len(stack);maxdep=max(maxdep,len(stack))
        for d,r in enumerate(stack,1):trace.append(tr("I",r,b,d))
        total=b
        while stack:
            r=stack.pop();total+=r
            if total>65535:
                fd=len(stack)+1
                diag=b"typed-fault Overflow recfold::sum@2.4 add_strict_u16\n"+tr("F",2,total,0)+tr("D",fd,r,b)
                trace.append(diag);return None
            if stack:se+=1;trace.append(tr("h",r,b,total))
            else:re_+=1;trace.append(tr("H",r,b,total))
        return total
    if k in FAULT_NATIVE:
        n,b=(255,32896) if k=="overflow_max" else (2,65535)
        need(sum_(n,b) is None and fd==(1 if k=="overflow_max" else 2),"mathematical overflow rank")
        return -signal.SIGILL,diag,b"".join(trace),counts()
    def finish(v):trace.append(tr("R",v,0,0));return v,b"",b"".join(trace),counts()
    for n in range(65):
        t+=1;trace.append(tr("T",1,0,0))
        if n==64:x+=1;trace.append(tr("X",0,1,0));break
        want=n*(n+1)//2
        if sum_(n,1 if k=="wrong_first" else 0)!=want:return finish(4)
        if sum_(n,7)!=want+7:return finish(5)
        if sum_(n,65535-want)!=65535:return finish(6)
    if sum_(255,32895)!=65535:return finish(7)
    if sum_(13,19)!=(111 if k=="wrong_tail" else 110):return finish(8)
    return finish(61)
def edges(b):
    out=bytearray();stack=[];maxdepth=0
    for line in b.decode().splitlines():
        if line.startswith("typed-fault "):continue
        k,*args=line.split();a,b,c=map(lambda q:int(q,16),args)
        if k=="I":
            need(c==len(stack)+1 and 1<=c<=256 and 0<=a<=255 and 0<=b<=65535,"actual native frame depth and ABI")
            if stack:need(stack[-1]==(a+1,b),"actual native decreasing rank and bias invariant")
            stack.append((a,b));maxdepth=max(maxdepth,c)
        elif k in ("h","H"):
            need(stack.pop()==(a,b) and ((k=="h")==bool(stack)) and c==b+a*(a+1)//2 and c<=65535,"actual non-tail unwind value/order")
            out+=struct.pack("<HHHH",0 if k=="h" else 1,a,b,c)
        elif k=="D":need(stack and (b,c)==stack[-1] and a==len(stack),"actual fault depth")
    return bytes(out),maxdepth
def backward_count(s):
    count=0
    for l in s.splitlines():
        m=re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]+\s+(b(?:\.[a-z]+)?|cbn?z|tbn?z)\s+.*?([0-9a-f]+)\s+<rattle_lowered_main(?:\+0x[0-9a-f]+)?>",l)
        if m and int(m[3],16)<int(m[1],16):count+=1
    return count
def run(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not actual native architecture")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));prior=json.loads((stage/"prior-host-results.json").read_text());wasm=json.loads((stage/"prior-wasm-observations.json").read_text());out={};machine={"x86_64":62,"aarch64":183}[arch]
    for k in (*CASES,*SYN):
        code,diag,trace,counts=oracle(k);original=None
        if k in VALID:
            need(code==VALID[k] and counts["completed_edges"]=={"exact":6510,"wrong_first":1,"wrong_tail":6510}[k] and counts["max_frames"]==(1 if k=="wrong_first" else 256) and wasm[k]["return"]==code,"closed source oracle")
        if k in CASES:
            original=int((stage/(k+".native.status")).read_text());interp=(stage/(k+".interp.status")).read_text()
            if k in VALID:need(code==original and interp==f"returned {code}\n","original parity")
            else:
                need(original==FAULT_NATIVE[k] and code==-signal.SIGILL and interp.startswith("faulted: Overflow\n") and "recfold::sum at [2, 4]: an assignment" in interp and interp.count("in recfold::sum")==counts["fault_depth"] and wasm[k]["trap"],"original interpreter fault and native mismatch")
            if arch=="x86_64":
                f=stage/(k+".native.elf");f.chmod(0o700);raw=f.read_bytes();need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16) in ((2,62),(3,62)),"original ELF")
                info=subprocess.check_output(["readelf","-h","-l",str(f)]);need(b"INTERP" not in info,"original ELF PT_INTERP");(stage/(k+".original-replay.elf.info")).write_bytes(info)
                z=subprocess.run([str(f.resolve())],capture_output=True,timeout=20)
                need((z.returncode,z.stdout,z.stderr)==(original,b"",b""),"fresh original x64 replay")
                for s,d in (("stdout",z.stdout),("stderr",z.stderr),("status",f"{z.returncode}\n".encode())):(stage/(k+".original-replay."+s)).write_bytes(d)
        rec=[]
        for obs in ((True,) if k in SYN else (False,True)):
            n=k+("-observe" if obs else "");p=stage/(n+".elf");raw=p.read_bytes()
            need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16)==(2,machine),"actual native ELF")
            z=subprocess.run([str(p.resolve())],capture_output=True,timeout=20);want=trace if obs else diag
            for s,d in (("stdout",z.stdout),("stderr",z.stderr),("status",f"{z.returncode}\n".encode())):(stage/(n+".execution."+s)).write_bytes(d)
            need((z.returncode,z.stdout,z.stderr)==(code,b"",want),"actual native trace mismatch "+n)
            r={"observed":obs,"argv":[],"sha256":h(raw),"size":len(raw),"machine":machine,"rc":z.returncode,"stdout":z.stdout.hex(),"stderr_sha256":h(z.stderr),"stderr_length":len(z.stderr)}
            if k in CASES:
                old=prior[k]["results"][int(obs)]
                need(all(r[q]==old[q] for q in ("observed","argv","rc","stdout","stderr_sha256","stderr_length")) and z.stderr==(stage/(k+"-host"+("-observe" if obs else "")+".stderr")).read_bytes(),"prior actual checked x64 trace")
            if obs:
                e,depth=edges(z.stderr);need(depth==counts["max_frames"] and len(e)==8*counts["completed_edges"],"actual observed recursion geometry")
                if k in CASES:need(e==(stage/(k+".prior-wasm.trace.u16le")).read_bytes() and len(e)==8*wasm[k]["completed_edges"],"actual exact K51 Wasm completed-edge order")
                (stage/(n+".completed-edges.u16le")).write_bytes(e);r["completed_edges_sha256"]=h(e);r["actual_max_depth"]=depth
            if arch=="aarch64":
                root=(stage/(n+".main")).read_text();entry=(stage/(n+".entry")).read_text();helper=(stage/(n+".helper")).read_text();abort=(stage/(n+".abort")).read_text()
                call=lambda s,sym:len(re.findall(r"\bbl\s+[0-9a-f]+\s+<"+sym+">",s))
                nc=call(root,"original_sum")
                need(nc==(5 if k in VALID else 1),"actual native root direct calls")
                need(call(helper,"original_sum")==1 and re.search(r"\bret\b",helper) and re.search(r"\bbl\s+[0-9a-f]+\s+<rattle_lowered_main>",entry),"actual native non-tail self-call and entry")
                if k in VALID:need(backward_count(root)>=1,"actual root loop backedge")
                if k in CASES:need(call(helper,"typed_fault")>=1 and re.search(r"\s00000000\s+",abort),"actual native overflow trap")
                r["actual_root_calls"]=nc;r["actual_self_calls"]=call(helper,"original_sum")
            rec.append(r)
        out[k]={"counters":counts,"original_native_x64_exit":original,"boundary":"valid parity" if k in VALID else "guarded source fault matches interpreter and native x64 mismatch outside IsSafe" if k in FAULT_NATIVE else "synthetic target-only guard refusal","results":rec}
    need(all(out[k]["results"][0]["rc"]==-signal.SIGTRAP for k in SYN),"runtime recursion refusal controls")
    (stage/"results.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"native_primary_roots":5,"native_observer_roots":5,"valid_codes":[61,4,8],"actual_wasm_exact_completed_edges":[6510,1,6510,255,1],"max_frames":256,"fault_depths":[1,2],"original_x64_fault_codes":[41,43],"synthetic_actual_guard_refusals":4,"typed_refusal_observations":56},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]),sys.argv[2])
