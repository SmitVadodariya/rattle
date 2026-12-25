"""Independent progressive wide-integer oracle plus archived x86 comparison."""
import hashlib,importlib.util,json,platform,re,resource,signal,struct,subprocess,sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[4]
DYN=ROOT/"universal/evidence/rv64-dynamic-arithmetic-20261226"
OLD=ROOT/"universal/evidence/rv64-native-panic-20261225"
sys.path.insert(0,str(OLD/"source/rv64-width-panic"))
sys.path.insert(0,str(DYN/"source/rv64-width-dynamic"))
import test as prior
WIDE=(0,2,4,6,8);NARROW=(1,3,5,7);MAX=2**64-1
BASE=[0x8000000000000001,129,0x100000000000053,0x80000001,0x200000000000077,255,0x300000000000079,0xffffffff,0x400000000000055]
def need(ok,why):
    if not ok:raise ValueError(why)
def h(x):return hashlib.sha256(x).hexdigest()
def additions():
    # Force every one of the four original guard sites, not just total overflow.
    # Include exact maximum, one below, one above, and each narrow mismatch
    # as early return even if the wide arguments would overflow.
    result=[]
    for seam in range(1,5):
        for reserve in (1,7,257,65537,2**32+1):
            for d in (-1,0,1):
                v=BASE.copy()
                for p in WIDE:v[p]=0
                # Spread exact prefix over all prior lanes while preserving total.
                for p in WIDE[1:seam]:v[p]=3+p
                v[0]=MAX-reserve-sum(v[p] for p in WIDE[1:seam])
                v[WIDE[seam]]=reserve+d
                result.append((f"directed-site-{seam}-reserve-{reserve}-delta-{d}",v))
    for pos in NARROW:
        for val in (0,1,(2**8-1 if pos in (1,5) else 2**32-1)):
            if val==BASE[pos]:continue
            v=BASE.copy();v[pos]=val
            for p in WIDE:v[p]=MAX
            result.append((f"forced-early-return-{pos}-{val}",v))
    return result
def oracle(v):
    if tuple(v[p] for p in NARROW)!=(129,0x80000001,255,0xffffffff):return 0,0
    x=v[0]
    for i,p in enumerate(WIDE[1:],1):
        x+=v[p]
        if x>MAX:return None,i
    return x,0
def main(stage,arch):
    if arch not in ("aarch64","x86_64") or platform.machine()!=arch:raise ValueError("wrong native host")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    binary=stage/"dynamic.elf";b=binary.read_bytes();digest=h(b);machine=struct.unpack_from("<H",b,18)[0]
    need(b[:6]==b"\x7fELF\x02\x01" and machine=={"aarch64":183,"x86_64":62}[arch],"target ELF identity")
    prior.negatives(stage)
    old=json.loads((stage/"prior-host-results.json").read_bytes())
    expected_panic=(stage/"checks/x64/overflow.stderr").read_bytes().replace(b"width-overflow.rt",b"rv64-abi-orig.rt")
    need(expected_panic==b"panicked at build/capsule/rv64-abi-orig.rt:10:5:\nattempt to add with overflow\n","exact typed original source position")
    output=[];guard=Counter()
    for idx,(label,v) in enumerate(prior.cases()+additions()):
        args=[f"{x:x}" for x in v]
        want,seam=oracle(v)
        if seam:guard[seam]+=1
        expected=(-signal.SIGILL,b"",expected_panic) if want is None else (0,f"{want:016x}\n".encode(),b"")
        r=subprocess.run([str(binary.resolve()),*args],capture_output=True,timeout=5)
        actual=r.returncode,r.stdout,r.stderr
        rec={"case":label,"argv":args,"returncode":r.returncode,"stdout":r.stdout.hex(),"stderr":r.stderr.hex(),"pass_check":actual==expected}
        output.append(rec)
        (stage/"native-cases.json").write_text(json.dumps(output,indent=1)+"\n")
        need(actual==expected,"real target mismatch "+label)
        if idx<198:need(rec==old["cases"][idx],"archived x86 result differs "+label)
    need(len(old["cases"])==198 and guard.keys()=={1,2,3,4},"missing prior or per-guard coverage")
    need(h(binary.read_bytes())==digest,"binary changed between tests")
    for i,k,leaf,exit_code in [(0,"original",0x8a00000000000199,73),(1,"mutant",0x8a0000000000019a,91)]:
        need(int(bytes.fromhex(output[i]["stdout"]),16)==leaf and (stage/(k+"-native.status")).read_text()==str(exit_code)+"\n" and (stage/(k+"-interpreter.status")).read_text()=="returned "+str(exit_code)+"\n","official root witnesses")
    rejects=[]
    for row in old["rejected"]:
        r=subprocess.run([str(binary.resolve()),*row["argv"]],capture_output=True,timeout=5)
        rec={"argv":row["argv"],"returncode":r.returncode,"stdout":r.stdout.hex(),"stderr":r.stderr.hex()}
        need(rec==row and (r.returncode,r.stdout,r.stderr)==(126,b"",b""),"invalid ABI input accepted")
        rejects.append(rec)
    need(len(rejects)==8,"invalid argument corpus")
    (stage/"negative-argv.json").write_text(json.dumps(rejects,indent=2)+"\n")
    if arch=="aarch64":
        m=(stage/"main.disasm").read_text(); l=(stage/"leaf.disasm").read_text()
        need(re.search(r"\bbl\s+[0-9a-f]+\s+<compiled_leaf>",m),"missing real ABI function call")
        need(re.search(r"\bstr\s+x\d+,\s*\[sp\]",m),"ninth argument not passed on stack")
        need(re.search(r"\bldr\s+x\d+,\s*\[sp(?:,\s*#(?:0x)?[0-9a-f]+)?\]",l),"ninth argument not consumed")
        need("rattle_failed_operator_at" in l and re.search(r"\bb\.(?:cs|hs|cc|lo|hi|ls)\s",l),"missing real checked overflow branch")
        need("udf" in (stage/"abort.disasm").read_text(),"not illegal-instruction abort")
        need(re.search(r"\bmov\s+x8, #0x11f\b",(stage/"report.disasm").read_text()) and "svc" in (stage/"report.disasm").read_text(),"not real AArch64 report syscall")
    report={"machine":machine,"ELF_sha256":digest,"named_cases":len(output),"unique_tuples":len({tuple(x["argv"]) for x in output}),"normal":sum(x["returncode"]==0 for x in output),"sigill":sum(x["returncode"]==-4 for x in output),"independent_x86_match":198,"checked_guard_overflows":dict(guard),"ABI_refusals":len(rejects),"typed_mutations_refused":7}
    (stage/"native-results.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main(Path(sys.argv[1]),sys.argv[2])
