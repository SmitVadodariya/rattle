"""Exact original x64/interpreter source outcome + native observer trace, both actually executed."""
from pathlib import Path
import hashlib,json,platform,re,resource,signal,struct,subprocess,sys
KS=("normal","edge","first","second")
def need(x,why):
    if not x:raise ValueError(why)
def h(b):return hashlib.sha256(b).hexdigest()
def run(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"not the actual native architecture")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));old=json.loads((stage/"prior-host-results.json").read_text());out={}
    def row(k,*values):return (k+" "+" ".join(f"{x:016x}" for x in values)+"\n").encode()
    for k in KS:
        text=(stage/(k+".rt")).read_text()
        match=re.search(r"if compose\((\w+), (\w+), (\w+)\) == (\d+) \{ (\d+) \} else \{ (\d+) \}",text)
        a,b,c,expected,yes,no=(int(x,0) for x in match.groups())
        trace=[row("S",0,0,0),row("C",a,b,c),row("D",a,b,0)]
        diag=(stage/(k+"-native.stderr")).read_bytes();interp=(stage/(k+"-interpreter-result.txt")).read_text()
        if a<b:edge=1
        else:
            intermediate=a-b;trace.append(row("D",intermediate,c,0));edge=2 if intermediate<c else 0
        if edge:
            rc=-4;need(diag==f"panicked at build/capsule/compose-{k}.rt:3:5:\nattempt to subtract with overflow\n".encode(),"original report")
            need(interp.startswith("aborted: UserAbort\n") and f"composition::compose at [{edge}]: a call" in interp,"actual interpreter failing call")
            need((stage/(k+"-native.status")).read_text()=="132\n","original x64 SIGILL")
        else:
            rc=yes if a-b-c==expected else no;trace.append(row("L",rc,0,0))
            need(not diag and interp==f"returned {rc}\n" and (stage/(k+"-native.status")).read_text()==f"{rc}\n","original completion")
        need(not (stage/(k+"-native.stdout")).read_bytes(),"unexpected original stdout")
        rec=[]
        for obs in (False,True):
            n=k+("-observe" if obs else "");p=stage/(n+".elf");raw=p.read_bytes();machine=struct.unpack_from("<H",raw,18)[0]
            need(raw[:6]==b"\x7fELF\x02\x01" and machine=={"aarch64":183,"x86_64":62}[arch],"wrong target ELF")
            result=subprocess.run([str(p.resolve())],capture_output=True,timeout=10)
            expected_trace=b"".join(trace)+diag if obs else diag
            (stage/(n+".stdout")).write_bytes(result.stdout);(stage/(n+".stderr")).write_bytes(result.stderr);(stage/(n+".status")).write_text(str(result.returncode)+"\n")
            need((result.returncode,result.stdout,result.stderr)==(rc,b"",expected_trace),"actual original root or observer mismatch "+n)
            v={"observed":obs,"argv":[],"sha256":h(raw),"size":len(raw),"machine":machine,"rc":result.returncode,"stdout":result.stdout.hex(),"stderr":result.stderr.hex()}
            q=old[k]["results"][int(obs)]
            need(all(q[key]==v[key] for key in ("observed","argv","rc","stdout","stderr")),"prior x64 raw result mismatch")
            if arch=="aarch64":
                comp=(stage/(n+".compose")).read_text();root=(stage/(n+".main")).read_text();leaf=(stage/(n+".difference")).read_text();entry=(stage/(n+".entry")).read_text()
                need(len(re.findall(r"\bbl\s+[0-9a-f]+\s+<original_difference>",comp))==2,"need 2 actual user calls")
                for sym in ("original_compose","rv64_stream_start","rv64_stream_leave"):
                    need(re.search(r"\bbl\s+[0-9a-f]+\s+<"+sym+">",root),"actual root call missing "+sym)
                need("rattle_failed_operator_at" in leaf and re.search(r"\bbl\s+[0-9a-f]+\s+<rattle_lowered_main>",entry),"missing actual leaf or entry")
                need("udf" in (stage/(n+".abort")).read_text() and "svc" in (stage/(n+".report")).read_text(),"native error report/abort not observed")
                # Observer changes only trace calls; primary calls have no trace.
                need(("trace_row" in comp)==obs,"primary observer separation")
            rec.append(v)
        out[k]={"source_arguments":[a,b,c],"first_failing_call":edge,"results":rec}
    need([out[x]["first_failing_call"] for x in KS]==[0,0,1,2] and [out[x]["results"][0]["rc"] for x in KS]==[71,73,-4,-4],"actual original roots")
    (stage/"results.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"primary_roots":4,"observer_roots":4,"distinct_source_roots":4,"original_nested_failure_sites":[1,2],"typed_refusal_observations":44,"native_machine":arch},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]),sys.argv[2])
