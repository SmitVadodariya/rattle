"""Run real AArch64 ELFs directly, compare with independent original x64 oracle."""
import hashlib,json,os,platform,re,resource,signal,struct,subprocess,sys
from pathlib import Path
CASES={"original":73,"mutant":91,"overflow":-signal.SIGILL,"relocated":-signal.SIGILL}
def h(b):return hashlib.sha256(b).hexdigest()
def need(ok,reason):
    if not ok:raise ValueError(reason)
def main(d):
    need(platform.machine()=="aarch64" and sys.byteorder=="little","native AArch64 host required")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    need((d/"abi.txt").read_bytes()==b"pointer=8/8,size_t=8,iovec=16/0/8,scalar=1/4/8\n","native target ABI geometry")
    results={}
    for prefix in ("","observe-"):
      for case,rc in CASES.items():
        n=prefix+case; binary=d/(n+".elf")
        raw=binary.read_bytes()
        need(raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16)==(2,183),"not a native AArch64 static ELF")
        asm=(d/(n+".disasm")).read_text()
        main=asm.split("<rattle_lowered_main>:\n",1)[1].split("\n\n",1)[0]
        leaf=asm.split("<original_leaf>:\n",1)[1].split("\n\n",1)[0]
        need(re.search(r"\bbl\s+[0-9a-f]+\s+<original_leaf>",main),"actual interprocedural call missing")
        need(re.search(r"\bstr\s+x\d+,\s*\[sp(?:,\s*#0)?\]",main),"ninth argument was not placed in stack slot")
        need(re.search(r"\bldr\s+x\d+,\s*\[sp(?:,\s*#(?:0x)?[0-9a-f]+)?\]",leaf),"stack argument was not read by leaf")
        if rc<0:need(re.search(r"\bb(?:l)?\s+[0-9a-f]+\s+<rattle_failed_operator_at>",leaf),"lost overflow panic call")
        p=subprocess.run([str(binary.resolve())],capture_output=True,timeout=5)
        report=(d/"inputs"/(case+"-x64.stderr")).read_bytes()
        (d/(n+".stdout")).write_bytes(p.stdout);(d/(n+".stderr")).write_bytes(p.stderr)
        need(p.returncode==rc and not p.stdout and p.stderr==report,"actual native outcome "+n)
        results[n]={"exit":p.returncode,"stderr_bytes":len(p.stderr),"stderr_sha256":h(p.stderr),"ELF_sha256":h(raw)}
    wrong=subprocess.run([str((d/"wrong-abi.elf").resolve())],capture_output=True,timeout=5)
    (d/"wrong-abi.stdout").write_bytes(wrong.stdout);(d/"wrong-abi.stderr").write_bytes(wrong.stderr)
    need(wrong.returncode==-signal.SIGTRAP and not(wrong.stdout or wrong.stderr),"ninth argument mutation failed to refuse distinctly")
    results["wrong-ninth-argument"]={"exit":wrong.returncode,"stderr_bytes":len(wrong.stderr)}
    for label in ("closed-report-fd","full-report-fd"):
        target=str((d/"overflow.elf").resolve())
        if label=="closed-report-fd":
            p=subprocess.run([target],stdout=subprocess.PIPE,stderr=subprocess.PIPE,preexec_fn=lambda:os.close(2),timeout=5)
            need(p.returncode==-signal.SIGILL and not(p.stdout or p.stderr),"closed report fd changed source abort behavior")
        else:
            with open("/dev/full","wb") as f:p=subprocess.run([target],stdout=subprocess.PIPE,stderr=f,timeout=5)
            need(p.returncode==-signal.SIGILL and not p.stdout,"ENOSPC report changed source abort behavior")
        (d/(label+".stdout")).write_bytes(p.stdout);(d/(label+".stderr")).write_bytes(p.stderr or b"")
        results[label]={"exit":p.returncode,"stdout_bytes":len(p.stdout),"stderr_bytes_captured":len(p.stderr or b"")}
    need(len(json.loads((d/"refusals.json").read_text()))==4,"missing typed admission negative")
    (d/"native-results.json").write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"direct_native_cases":8,"exact_Panic_reports":4,"ABI_stack_refusals":1,"report_error_abort_controls":2,"typed_admission_refusals":4,"target":platform.machine()},sort_keys=True))
if __name__=="__main__":main(Path(sys.argv[1]))
