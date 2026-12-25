"""Independent mixed-width source behavior and test-only dynamic ABI zero-extension guard."""
from pathlib import Path
import hashlib,json,platform,re,resource,signal,struct,subprocess,sys
KS=("addok","addfail","subok","subfail","tag2","tag255")
def need(x,why):
    if not x:raise ValueError(why)
def h(b):return hashlib.sha256(b).hexdigest()
def classify(a,b,t):
    if t==0:
        v=a+b
        return (v,"add",3) if v>=2**64 else (v,None,0)
    if t==1:
        v=a-b
        return (v,"subtract",6) if v<0 else (v,None,0)
    return (b,None,0)
def report(k,reason,line):
    return f"panicked at build/capsule/route-{k}.rt:{line}:5:\nattempt to {reason} with overflow\n".encode()
def run(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not native target")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));old=json.loads((stage/"prior-host-results.json").read_text());out={}
    def trace(k,*vals):return (k+" "+" ".join(f"{v:016x}" for v in vals)+"\n").encode()
    machine={"aarch64":183,"x86_64":62}[arch]
    for k in KS:
        m=re.search(r"if route\((\w+), (\w+), (\w+)\) == (\w+) \{ (\d+) \} else \{ (\d+) \}",(stage/(k+".rt")).read_text())
        a,b,t,c,yes,no=(int(v,0) for v in m.groups())
        need(0<=a<2**64 and 0<=b<2**32 and 0<=t<256,"source widths")
        v,reason,line=classify(a,b,t);tr=trace("S",0,0,0)+trace("R",a,b,t)
        if t in (0,1):tr+=trace("A" if t==0 else "B",a,b,0)
        diag=(stage/(k+"-native.stderr")).read_bytes();interp=(stage/(k+"-interpreter-result.txt")).read_text();orig=(stage/(k+"-native.status")).read_text()
        if reason:
            rc=-4;need(diag==report(k,reason,line) and orig=="132\n" and interp.startswith("aborted: UserAbort\n"),"original diagnostic")
            need("route_fixture::"+("checked_add" if reason=="add" else "checked_sub") in interp and "route_fixture::route" in interp,"actual selected original call")
        else:
            rc=yes if v==c else no;need(not diag and orig==f"{rc}\n" and interp==f"returned {rc}\n","original return")
            tr+=trace("L",rc,0,0)
        rows=[]
        for obs in (False,True):
            n=k+("-observe" if obs else "");path=stage/(n+".elf");raw=path.read_bytes()
            need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16)==(2,machine),"actual freestanding ELF")
            z=subprocess.run([str(path.resolve())],capture_output=True,timeout=10)
            (stage/(n+".stdout")).write_bytes(z.stdout);(stage/(n+".stderr")).write_bytes(z.stderr);(stage/(n+".status")).write_text(str(z.returncode)+"\n")
            need((z.returncode,z.stdout,z.stderr)==(rc,b"",tr+diag if obs else diag),"actual primary/observer behavior "+n)
            rec={"observed":obs,"argv":[],"sha256":h(raw),"size":len(raw),"machine":machine,"rc":z.returncode,"stdout":z.stdout.hex(),"stderr":z.stderr.hex()}
            need(all(rec[key]==old[k]["results"][int(obs)][key] for key in ("observed","argv","rc","stdout","stderr")),"prior x64 raw behavior")
            if arch=="aarch64":
                route=(stage/(n+".route")).read_text();root=(stage/(n+".main")).read_text();entry=(stage/(n+".entry")).read_text()
                for name in ("original_checked_add","original_checked_sub"):need(len(re.findall(r"\bbl\s+[0-9a-f]+\s+<"+name+">",route))==1,"real nested branch call")
                for name in ("original_route","rv64_stream_start","rv64_stream_leave"):need(re.search(r"\bbl\s+[0-9a-f]+\s+<"+name+">",root),"root direct call")
                for f in ("checked_add","checked_sub"):need("rattle_failed_operator_at" in (stage/(n+"."+f)).read_text(),"actual checked helper abort")
                need(re.search(r"\bbl\s+[0-9a-f]+\s+<rattle_lowered_main>",entry),"freestanding entry")
                need(("trace_row" in route)==obs and "udf" in (stage/(n+".abort")).read_text() and "svc" in (stage/(n+".report")).read_text(),"primary/observer or native report/abort")
            rows.append(rec)
        out[k]={"source_arguments":[a,b,t],"checked_failure":reason,"results":rows}
    need([out[k]["results"][0]["rc"] for k in KS]==[81,-4,83,-4,85,86],"original root outcomes")
    (stage/"results.json").write_text(json.dumps(out,indent=2)+"\n")
    # Explicit dynamic ABI supplementary lane: same admitted route/helper source,
    # test-only caller passes full registers with controlled upper bits on ARM.
    p=stage/"abi-probe.elf";raw=p.read_bytes();need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==machine,"probe ELF")
    rows=[]
    for a in (0,0xffffffff,0x8000000000000000,2**64-1):
      for b in (0,1,0x7fffffff,0x80000000,0xffffffff):
        for t in (0,1,2,255):
          v,reason,line=classify(a,b,t)
          expected=(-4,b"",report("addok",reason,line)) if reason else (0,f"{v:016x}\n".encode(),b"")
          for dirty in (False,True):
            rb=b|(0xdeadbeef00000000 if dirty else 0);rt=t|(0xaaaabbbbccccdd00 if dirty else 0)
            argv=[f"{x:x}" for x in (a,rb,rt)];r=subprocess.run([str(p.resolve()),*argv],capture_output=True,timeout=5)
            need((r.returncode,r.stdout,r.stderr)==expected,"narrow ABI zero-extension mismatch "+str(argv))
            rows.append({"argv":argv,"narrow_arguments":[a,b,t],"noncanonical_upper_bits":dirty,"rc":r.returncode,"stdout":r.stdout.hex(),"stderr":r.stderr.hex()})
    need(h(p.read_bytes())==h(raw) and len(rows)==160,"single unchanged ABI probe")
    if arch=="aarch64":
        d=(stage/"abi-probe.wrapper").read_text()
        need(re.search(r"\bbl\s+[0-9a-f]+\s+<original_route>",d),"missing actual full-register bridge")
        need(not re.search(r"\b(?:and|uxtb|uxtw|sxtb|sxtw|mov)\s+[wx][12],",d),"test-only bridge modified input registers")
    (stage/"probe-results.json").write_text(json.dumps({"machine":machine,"ELF_sha256":h(raw),"rows":rows},indent=2)+"\n")
    print(json.dumps({"native_primary_roots":6,"native_observer_roots":6,"typed_refusal_observations":96,"ABI_probe_rows":160,"canonical_and_poisoned_pairs":80,"probe_normal":sum(x["rc"]==0 for x in rows),"probe_SIGILL":sum(x["rc"]==-4 for x in rows)},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]),sys.argv[2])
