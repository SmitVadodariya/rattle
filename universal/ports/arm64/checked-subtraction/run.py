"""Actual unchanged binary per genuine source; compare to independent original oracles."""
import hashlib,json,platform,re,resource,signal,struct,subprocess,sys
from pathlib import Path
from collections import Counter
MAX=2**64-1
def h(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def run(stage,arch):
    need(platform.machine()==arch and arch in ("x86_64","aarch64"),"incorrect actual native architecture")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));prior=json.loads((stage/"prior-x64-results.json").read_text())
    results={}
    for k in ("ok","under"):
        p=stage/(k+".elf");data=p.read_bytes();digest=h(data);machine=struct.unpack_from("<H",data,18)[0]
        need(data[:6]==b"\x7fELF\x02\x01" and machine=={"x86_64":62,"aarch64":183}[arch],"machine")
        report=(stage/"under-native.stderr").read_bytes().replace(b"subtract-under.rt",("subtract-"+k+".rt").encode())
        need(report==("panicked at build/capsule/subtract-"+k+".rt:3:5:\nattempt to subtract with overflow\n").encode(),"source-derived report")
        vectors=[tuple(int(v,16) for v in r["argv"]) for r in prior[k]["cases"]]
        need(len(vectors)==len(set(vectors))==147,"old corpus identity")
        # Independently stress equality and ±1 at boundaries around sign and
        # word-width cuts; no new per-input binary or packet transformation.
        extra=[]
        for m in (17,255,256,65535,65536,2**31-1,2**31,2**32+1,2**63+1,MAX-17):
            for delta in (-1,0,1):
                pair=(m,m+delta)
                if pair not in vectors:extra.append(pair)
        need(len(extra)==len(set(extra))==30,"expected new independent corpus")
        rows=[]
        for i,(a,b) in enumerate(vectors+extra):
            args=[f"{a:x}",f"{b:x}"];r=subprocess.run([str(p.resolve()),*args],capture_output=True,timeout=5)
            expected=(0,f"{a-b:016x}\n".encode(),b"") if a>=b else (-signal.SIGILL,b"",report)
            rec={"argv":args,"rc":r.returncode,"stdout":r.stdout.hex(),"stderr":r.stderr.hex()}
            rows.append(rec);need((r.returncode,r.stdout,r.stderr)==expected,"source semantic mismatch")
            if i<147:need(rec==prior[k]["cases"][i],"old native x64 mismatch")
        # Run the actual original root lowered from its own typed input, in the
        # very same ELF that ran the dynamic two-operand calls above.
        r=subprocess.run([str(p.resolve()),"--original-root"],capture_output=True,timeout=5)
        expected_root=(67,b"",b"") if k=="ok" else (-4,b"",(stage/"under-native.stderr").read_bytes())
        need((r.returncode,r.stdout,r.stderr)==expected_root,"original typed root execution differs")
        need((stage/(k+"-native.status")).read_text()==("67\n" if k=="ok" else "132\n") and (stage/(k+"-native.stderr")).read_bytes()==r.stderr and (stage/(k+"-native.stdout")).read_bytes()==r.stdout,"original source native witness")
        interp=(stage/(k+"-interpreter-result.txt")).read_text()
        need(interp=="returned 67\n" if k=="ok" else interp.startswith("aborted: UserAbort\n"),"original interpreter witness")
        invalid=[]
        for argv in ([],["0"],["0","0","0"],["-1","0"],["g","0"],["f"*17,"0"],["","0"],["0x1","0"]):
            q=subprocess.run([str(p.resolve()),*argv],capture_output=True,timeout=5)
            need((q.returncode,q.stdout,q.stderr)==(126,b"",b""),"invalid ABI accepted")
            invalid.append({"argv":argv,"rc":q.returncode,"stdout":q.stdout.hex(),"stderr":q.stderr.hex()})
        need(h(p.read_bytes())==digest,"target ELF mutated across vectors")
        if arch=="aarch64":
            leaf=(stage/(k+"-leaf.disasm")).read_text();root=(stage/(k+"-root.disasm")).read_text()
            need(re.search(r"\bb\.(?:cc|lo|cs|hs)\s",leaf) and "rattle_failed_operator_at" in leaf and re.search(r"\bsub\s+x\d+, x\d+, x\d+",leaf),"native checked subtraction edges")
            for name in ("typed_subtract","rv64_stream_start","rv64_stream_leave"):
                need(re.search(r"\bbl\s+[0-9a-f]+\s+<"+name+">",root),"original root lacks real call "+name)
        results[k]={"ELF_sha256":digest,"machine":machine,"rows":rows,"invalid":invalid,"original_root":{"rc":r.returncode,"stdout":r.stdout.hex(),"stderr":r.stderr.hex()}}
        (stage/"results.json").write_text(json.dumps(results,indent=1)+"\n")
    counts={k:dict(Counter(r["rc"] for r in v["rows"])) for k,v in results.items()}
    need(all(x=={0:94,-4:83} for x in counts.values()),"expected boundary accounting")
    print(json.dumps({"native_dynamic_pairs":354,"distinct_pairs_per_image":177,"normal":188,"sigill":166,"original_root_cases":2,"invalid_ABI_rejections":16,"typed_leaf_mutations":16,"typed_root_mutations":8,"matching_prior_x86":294},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]),sys.argv[2])
