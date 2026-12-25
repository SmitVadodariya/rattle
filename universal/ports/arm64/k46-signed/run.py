"""Native replay independent of lowerer and prior validation. Signed faults explicit."""
from pathlib import Path
import hashlib,json,platform,re,resource,struct,subprocess,sys,signal
CASES=("exact","swapped","wrong_high","narrow_neg","narrow_pos","overflow_neg","overflow_pos")
VALID={"exact":42,"swapped":4,"wrong_high":5}
FARGS={"narrow_neg":(0,-129),"narrow_pos":(0,128),"overflow_neg":(1,-10923),"overflow_pos":(1,16384)}
PROBE=[(-128,127),(-128,-128),(127,-128),(127,127),(-1,-1000),(1,1000),(0,-128),(0,127),(0,0),(127,-10922),(127,16383),(1,-10922),(-1,16382),(-2,16381),(-127,-127),(-64,63)]
def need(x,why):
    if not x:raise ValueError(why)
def h(b):return hashlib.sha256(b).hexdigest()
def tr(k,*vals):return (k+" "+" ".join(f"{v%(1<<64):016x}" for v in vals)+"\n").encode()
class Fault(Exception):
    def __init__(self,kind,site,op,num):self.reason=(kind,site,op,num)
def guarded(v,width,kind,site,op):
    if not -(1<<(width-1))<=v<(1<<(width-1)):raise Fault(kind,site,op,v)
    return v
def mathmix(a,b):
    x=guarded(a,16,1,"1","cast_i8_to_i16")
    y=guarded(b,8,1,"3.1","cast_i16_to_i8") if a==0 else b
    less=x<y
    u=guarded(x*(3 if less else 5),16,2,"5.1","mul_strict_i16")
    v=guarded(y*(2 if less else 3),16,2,"5.2","mul_strict_i16")
    return guarded(u-v if less else u+v,16,2,"5.3","sub_strict_i16" if less else "add_strict_i16")
def diagnostic(fault):
    kind,site,op,num=fault.reason
    return (f"typed-fault {('LossyCast' if kind==1 else 'Overflow')} signedlib::mix@{site} {op}\n".encode()+tr("F",kind,num,0))
def oracle(k):
    log=[tr("S",0,0,0)]
    hentry=hret=loops=exits=0;primary=b""
    def call(a,b):
        nonlocal hentry,hret
        hentry+=1;log.append(tr("I",a,b,0));v=mathmix(a,b);hret+=1;log.append(tr("H",a,b,v));return v
    def loop(i):
        nonlocal loops
        loops+=1;log.append(tr("T",i,0,0))
    def leave(i):
        nonlocal exits
        exits+=1;log.append(tr("X",i,1,0))
    def counts():return dict(helper_entries=hentry,helper_returns=hret,loop_headers=loops,structured_exits=exits)
    def finish(code):
        log.append(tr("R",code,0,0));return code,primary,b"".join(log),counts()
    if k in FARGS:
        try:call(*FARGS[k])
        except Fault as f:
            primary=diagnostic(f);log.append(primary)
            want={"narrow_neg":(1,"3.1","cast_i16_to_i8",-129),"narrow_pos":(1,"3.1","cast_i16_to_i8",128),"overflow_neg":(2,"5.2","mul_strict_i16",-32769),"overflow_pos":(2,"5.2","mul_strict_i16",32768)}
            need(f.reason==want[k],"independent mathematical fault geometry")
            return -signal.SIGILL,primary,b"".join(log),counts()
        raise ValueError("original fault expected")
    if k.startswith("signed-probe"):
        for i,(a,b) in enumerate(PROBE):
            clean=call(a,b)
            dirty=call(a&0x7f,b&0x7fff) if k.endswith("sign-erased") else call(a,b)
            log.append(tr("P",i,clean,dirty))
            if clean!=dirty:return finish(95)
        return finish(42)
    for a in range(-128,129):
        loop(1)
        if a==128:leave(0);break
        for b in range(-8,10):
            loop(3)
            if b==9:leave(2);break
            got=call(b,a) if k=="swapped" else call(a,b)
            if got!=(3*a-2*b if a<b else 5*a+3*b):return finish(4)
        if call(a,-128)!=5*a-384:return finish(7)
        if call(a,127)!=(3*a-254 if a<127 else 1016):return finish(8)
    if call(1,1000)!=(-1996 if k=="wrong_high" else -1997):return finish(5)
    if call(-1,-1000)!=-3005:return finish(6)
    return finish(42)
def backward_count(s):
    out=0
    for line in s.splitlines():
        m=re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]+\s+(b(?:\.[a-z]+)?|cbn?z|tbn?z)\s+.*?([0-9a-f]+)\s+<rattle_lowered_main(?:\+0x[0-9a-f]+)?>",line)
        if m and int(m[3],16)<int(m[1],16):out+=1
    return out
def run(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not actual native architecture")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));prior=json.loads((stage/"prior-host-results.json").read_text());out={};machine={"x86_64":62,"aarch64":183}[arch]
    expected_counts={"exact":(4866,4866,4865,257),"swapped":(1,1,2,0),"wrong_high":(4865,4865,4865,257),"signed-probe":(32,32,0,0),"signed-probe-sign-erased":(2,2,0,0)}
    for k in FARGS:expected_counts[k]=(1,0,0,0)
    for k in (*CASES,"signed-probe","signed-probe-sign-erased"):
        code,diag,trace,counts=oracle(k)
        need(tuple(counts.values())==expected_counts[k],"independent source counts")
        original=None
        if k in CASES:
            original=int((stage/(k+".native.status")).read_text());interp=(stage/(k+".interp.status")).read_text()
            if k in VALID:need(code==VALID[k]==original and interp==f"returned {code}\n" and diag==b"","valid original parity")
            else:
                kind="LossyCast" if k.startswith("narrow") else "Overflow";coord="3, 1" if k.startswith("narrow") else "5, 2"
                need(original==43 and code==-signal.SIGILL and interp.startswith("faulted: "+kind+"\n") and f"in signedlib::mix at [{coord}]: an assignment" in interp,"original native/interpreter mismatch")
            if arch=="x86_64":
                f=stage/(k+".native.elf");f.chmod(0o700);raw=f.read_bytes();need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16) in ((2,62),(3,62)),"original ELF")
                info=subprocess.check_output(["readelf","-h","-l",str(f)]);need(b"INTERP" not in info,"original ELF unexpectedly uses interpreter");(stage/(k+".original-replay.elf.info")).write_bytes(info)
                z=subprocess.run([str(f.resolve())],capture_output=True,timeout=20)
                need((z.returncode,z.stdout,z.stderr)==(original,b"",b""),"fresh official original x64 actual replay")
                (stage/(k+".original-replay.stdout")).write_bytes(z.stdout);(stage/(k+".original-replay.stderr")).write_bytes(z.stderr);(stage/(k+".original-replay.status")).write_text(str(z.returncode)+"\n")
        rec=[]
        for obs in ((True,) if k.startswith("signed-probe") else (False,True)):
            n=k+("-observe" if obs else "");p=stage/(n+".elf");raw=p.read_bytes()
            need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16)==(2,machine),"actual native ELF")
            z=subprocess.run([str(p.resolve())],capture_output=True,timeout=20);want=trace if obs else diag
            (stage/(n+".execution.stdout")).write_bytes(z.stdout);(stage/(n+".execution.stderr")).write_bytes(z.stderr);(stage/(n+".execution.status")).write_text(str(z.returncode)+"\n")
            need((z.returncode,z.stdout,z.stderr)==(code,b"",want),"actual machine trace mismatch "+n)
            r={"observed":obs,"argv":[],"sha256":h(raw),"size":len(raw),"machine":machine,"rc":z.returncode,"stdout":z.stdout.hex(),"stderr_sha256":h(z.stderr),"stderr_length":len(z.stderr)}
            if k in CASES:
                old=prior[k]["results"][int(obs)]
                need(all(r[key]==old[key] for key in ("observed","argv","rc","stdout","stderr_sha256","stderr_length")) and z.stderr==(stage/(k+"-host"+("-observe" if obs else "")+".stderr")).read_bytes(),"previous actual checked x64 trace")
            if arch=="aarch64":
                root=(stage/(n+".main")).read_text();entry=(stage/(n+".entry")).read_text();helper=(stage/(n+".helper")).read_text();abort=(stage/(n+".abort")).read_text()
                call_sites=len(re.findall(r"\bbl\s+[0-9a-f]+\s+<original_mix>",root))
                if k in VALID:need(5<=call_sites<=7 and backward_count(root)>=2,"native signed loops and helper edges")
                elif k in FARGS:need(call_sites==1,"native direct signed fault helper edge")
                need(re.search(r"\bbl\s+[0-9a-f]+\s+<rattle_lowered_main>",entry),"freestanding entry call")
                need(re.search(r"\bbl\s+[0-9a-f]+\s+<typed_fault>",helper),"native typed fault branch")
                need(re.search(r"\s00000000\s+",abort),"real AArch64 illegal opcode")
                if k.startswith("signed-probe"):
                    for nm in ("clean","erased" if k.endswith("sign-erased") else "dirty"):
                        asm=(stage/(n+".probe-"+nm)).read_text();need(re.search(r"\bb\s+[0-9a-f]+\s+<original_mix>",asm),"actual ABI wrapper call")
                    need("sxtb" in (stage/(n+".probe-clean")).read_text() and "sxth" in (stage/(n+".probe-clean")).read_text(),"actual clean signed extensions")
                    if k=="signed-probe":need("orr" in (stage/(n+".probe-dirty")).read_text(),"dirty upper bits sent")
                r["actual_direct_call_sites"]=call_sites;r["actual_backwards_branch_count"]=backward_count(root)
            rec.append(r)
        out[k]={"counters":counts,"original_native_x64_exit":original,"boundary":"valid parity" if k in VALID else "fault guard matches source fault, original x64 mismatch retained; outside IsSafe" if k in FARGS else "synthetic target-only register stress","results":rec}
    need(out["signed-probe"]["results"][0]["rc"]==42 and out["signed-probe-sign-erased"]["results"][0]["rc"]==95,"sign erasure negative")
    (stage/"results.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"native_primary_roots":7,"native_observer_roots":7,"source_fault_cases":4,"valid_codes":[42,4,5],"fault_values":[-129,128,-32769,32768],"original_x64_fault_codes":[43]*4,"synthetic_signed_pairs":16,"synthetic_register_calls":32,"sign_erasure_detected":True,"typed_refusal_observations":71},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]),sys.argv[2])
