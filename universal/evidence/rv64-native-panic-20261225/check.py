"""Readback for exact hosted RV64 native, cross, and diagnostic Actions artifacts.
No stored executable is run. Native success is the archived host test receipt.
"""
from pathlib import Path,PurePosixPath
import hashlib,io,json,re,stat,struct,sys,zipfile

PINS={
 "physical-exact.zip":(10327,"19ccffa49652679283d0529bc63caca18249059ca7c9c7781945445902b25069"),
 "cross-exact.zip":(288148,"42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a"),
 "qemu-diagnostic.zip":(12917,"afd3dc4837399da8ff67653fca2aea96b76e74ea67840baf10f320c218ec4dee")
}
BUILD="c00bc4e300f3a6ae597e2f23d105c152268d6ab2"
ORACLE={
 "original":(73,b""),
 "mutant":(91,b""),
 "overflow":(-4,b"panicked at build/capsule/width-overflow.rt:10:5:\nattempt to add with overflow\n"),
 "relocated":(-4,b"panicked at build/capsule/width-relocated.rt:21:5:\nattempt to add with overflow\n")
}
def need(x,why):
    if not x: raise ValueError(why)
def sha(b): return hashlib.sha256(b).hexdigest()
def load(path,pin):
    b=Path(path).read_bytes();need((len(b),sha(b))==PINS[pin],pin+" transport digest")
    z=zipfile.ZipFile(io.BytesIO(b))
    names=z.namelist();need(z.testzip() is None and len(set(names))==len(names),pin+" CRC/duplicate")
    for x in z.infolist():
        p=PurePosixPath(x.filename)
        need(not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(x.external_attr>>16),pin+" unsafe member")
    return z
def qtrace(t):
    need(len(re.findall(rb"^\d+ Unknown syscall 287$",t,re.M))==1 and
         len(re.findall(rb"^\d+ Unknown syscall \d+$",t,re.M))==1 and
         len(re.findall(rb"^--- SIGILL \{si_signo=SIGILL, si_code=1, si_addr=0x[0-9a-fA-F]+\} ---$",t,re.M))==1,
         "missing exact QEMU pwritev2 capability trace")
def main(paths):
    p,c,d=[load(path,pin) for path,pin in zip(paths,PINS)]
    manifest=c.read("input.sha256")
    need(p.read("input.sha256")==manifest,"cross and native manifests differ")
    listed={}
    for line in manifest.decode().splitlines():
        digest,name=line.split("  ",1);need(name not in listed,"duplicate manifest")
        listed[name]=digest;need(sha(c.read(name))==digest,"bad cross member "+name)
    need(set(listed)|{"input.sha256"}==set(c.namelist()),"unmanifested cross members")
    for member in ("proof.json","provenance.txt"):
        need(p.read(member)==c.read(member),"native/cross "+member)
    need(c.read("provenance.txt")==f"Typed_input=17859622500\nBuild={BUILD}\n".encode(),"wrong tested revision")
    host=p.read("host.txt")
    need(b"Linux riscv64\n" in host and b"Scaleway EM-RV1" in host and b"thead,th1520" in host and b"qemu" not in host.lower(),"not native RISC-V identity")
    x,n,q,proof=map(json.loads,(c.read("x64.json"),p.read("native.json"),c.read("qemu.json"),c.read("proof.json")))
    expected={prefix+k for prefix in ("","observe-") for k in ORACLE}
    need(set(n)==set(q)==expected and set(x)==set(proof)==set(ORACLE),"missing/extra case")
    for k,(ret,report) in ORACLE.items():
        need(c.read("checks/x64/"+k+".stderr")==report and c.read("checks/x64/"+k+".stdout")==b"","x64 streams "+k)
        need(x[k]["returncode"]==ret and x[k]["report_status"]=="exact-oracle","x64 status "+k)
        for prefix in ("","observe-"):
            label=prefix+k;a,b=q[label],n[label]
            elf=c.read(label+".elf")
            need(elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",elf,18)[0]==243,"not ELF64 RISC-V "+label)
            need(sha(elf)==a["elf_sha256"]==b["elf_sha256"],"different native ELF "+label)
            need(a["returncode"]==b["returncode"]==ret and a["stdout_bytes"]==b["stdout_bytes"]==0,"wrong exits/stdout "+label)
            need(p.read("checks/native/"+label+".stdout")==b"" and c.read("checks/qemu/"+label+".stdout")==b"","actual stdout "+label)
            need(b["report_status"]=="exact-oracle" and p.read("checks/native/"+label+".stderr")==report and b["stderr_sha256"]==sha(report) and b["stderr_bytes"]==len(report),"native stderr "+label)
            if report:
                need(a["report_status"]=="emulator-unsupported-pwritev2" and a["stderr_bytes"]==0 and a["signal"]==b["signal"]=="SIGILL","emulator panic classification "+label)
                need(c.read("checks/qemu/"+label+".stderr")==b"","emulator actually emitted report?")
                qtrace(c.read("checks/qemu/"+label+".strace"))
                need(c.read("checks/qemu/"+label+".strace.stdout")==b"","QEMU trace stdout")
                qtrace(d.read(label+".strace"))
            else:
                need(a==b and c.read("checks/qemu/"+label+".stderr")==report,"normal QEMU/native parity "+label)
    need(b"direct_exec=true same_elf=true original_normal_path=true checked_add_panic=true" in p.read("result.txt"),"missing native completion")
    print(json.dumps({"native_direct_cases":8,"genuine_x86_64_oracles":4,"qemu_normal_exact":4,"qemu_panic_signal_only":4,
       "native_panic_reports_exact":4,"cross_manifest_members":len(listed),"zip_members":[len(z.namelist()) for z in (p,c,d)],
       "host":host.decode().splitlines(),"compiler_proof":False},indent=2))
if __name__=="__main__":
    main(sys.argv[1:] or [Path(__file__).with_name(p) for p in PINS])
