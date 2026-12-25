"""Fresh native root/observer executions, independently enumerated original helper/loop/exit trace."""
from pathlib import Path
import hashlib,json,platform,re,resource,struct,subprocess,sys
CASES=("exact","swapped","wrong_high")
def tr(k,*vals):return (k+" "+" ".join(f"{x:016x}" for x in vals)+"\n").encode()
def need(x,why):
    if not x:raise ValueError(why)
def h(b):return hashlib.sha256(b).hexdigest()
def mathmix(a,b):
    return 3*a+5*b if a<b else 7*a+11*b
def oracle(k):
    trace=[tr("S",0,0,0)];calls=loops=exits=0
    def call(a,b):
        nonlocal calls
        v=mathmix(a,b);need(0<=a<=255 and 0<=b<=65535 and 0<=v<=65535,"permitted range");calls+=1;trace.append(tr("H",a,b,v));return v
    def loop(i):
        nonlocal loops
        loops+=1;trace.append(tr("T",i,0,0))
    def leave(i):
        nonlocal exits
        exits+=1;trace.append(tr("X",i,1,0))
    def finish(code):
        trace.append(tr("R",code,0,0));return code,b"".join(trace),{"helper_calls":calls,"loop_headers":loops,"structured_exits":exits}
    a=0
    while True:
        loop(1)
        if a>=256:leave(0);break
        b=0
        while True:
            loop(3)
            if b>=17:
                leave(0 if k=="wrong-exit" else 2);break
            got=call(b,a) if k=="swapped" else call(a,b)
            if got!=mathmix(a,b):return finish(4)
            b+=1
        if k=="wrong-exit":break
        if call(a,513)!=3*a+2565:return finish(8)
        a+=1
    if call(2,513)!=(2572 if k=="wrong_high" else 2571):return finish(5)
    if call(255,3)!=1818:return finish(6)
    return finish(33)
def backwards(s):
    count=0
    for line in s.splitlines():
        m=re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]+\s+(b(?:\.[a-z]+)?|cbn?z|tbn?z)\s+.*?([0-9a-f]+)\s+<rattle_lowered_main(?:\+0x[0-9a-f]+)?>",line)
        if m and int(m[3],16)<int(m[1],16):count+=1
    return count
def run(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not actual native architecture")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));prior=json.loads((stage/"prior-host-results.json").read_text());out={};machine={"x86_64":62,"aarch64":183}[arch]
    expected_counts={"exact":(4610,4865,257),"swapped":(2,3,0),"wrong_high":(4609,4865,257),"wrong-exit":(19,19,1)}
    for k in (*CASES,"wrong-exit"):
        code,trace,counts=oracle(k)
        need(tuple(counts[n] for n in ("helper_calls","loop_headers","structured_exits"))==expected_counts[k],"source mathematical count")
        if k!="wrong-exit":
            need((stage/(k+".native.status")).read_text()==f"{code}\n" and (stage/(k+".interp.status")).read_text()==f"returned {code}\n","original compiled/interpreted outcome")
            need(code=={"exact":33,"swapped":4,"wrong_high":5}[k],"distinct exact source variant")
        rec=[]
        for obs in ((True,) if k=="wrong-exit" else (False,True)):
            n=k+("-observe" if obs else "");p=stage/(n+".elf");raw=p.read_bytes()
            need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16)==(2,machine),"native ELF")
            z=subprocess.run([str(p.resolve())],capture_output=True,timeout=20);want=trace if obs else b""
            (stage/(n+".execution.stdout")).write_bytes(z.stdout);(stage/(n+".execution.stderr")).write_bytes(z.stderr);(stage/(n+".execution.status")).write_text(str(z.returncode)+"\n")
            need((z.returncode,z.stdout,z.stderr)==(code,b"",want),"actual machine trace mismatch "+n)
            r={"observed":obs,"argv":[],"sha256":h(raw),"size":len(raw),"machine":machine,"rc":z.returncode,"stdout":z.stdout.hex(),"stderr_sha256":h(z.stderr),"stderr_length":len(z.stderr)}
            if k!="wrong-exit":
                old=prior[k]["results"][int(obs)]
                need(all(r[key]==old[key] for key in ("observed","argv","rc","stdout","stderr_sha256","stderr_length")) and z.stderr==(stage/(k+"-host"+("-observe" if obs else "")+".stderr")).read_bytes(),"previous authentic dynamic x64 trace")
            if arch=="aarch64":
                root=(stage/(n+".main")).read_text();entry=(stage/(n+".entry")).read_text()
                if k!="wrong-exit":
                    need(len(re.findall(r"\bbl\s+[0-9a-f]+\s+<original_mix>",root))==4,"4 real typed helper calls")
                    need(backwards(root)>=2,"native main lacks real backedges")
                need(re.search(r"\bbl\s+[0-9a-f]+\s+<rattle_lowered_main>",entry),"freestanding entry call")
                need(("trace_row" in root)==obs,"observer separation")
                r["actual_backwards_branch_count"]=backwards(root)
            rec.append(r)
        out[k]={"counters":counts,"results":rec}
    # Negative compiled target leaves code 33, so only full trace catches
    # mispatched structured exit versus original complete nested iteration.
    need(out["wrong-exit"]["results"][0]["rc"]==out["exact"]["results"][1]["rc"]==33,"wrong-exit positive-return negative")
    need((stage/"wrong-exit-observe.execution.stderr").read_bytes()!=(stage/"exact-observe.execution.stderr").read_bytes(),"wrong-exit trace was not detected")
    (stage/"results.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"native_primary_roots":3,"native_observer_roots":3,"typed_refusal_observations":37,"actual_helper_counts":[4610,2,4609],"actual_loop_headers":[4865,3,4865],"actual_structured_exits":[257,0,257],"wrong_exit_return_still33":True,"wrong_exit_helpers":19,"wrong_exit_trace_detected":True},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]),sys.argv[2])
