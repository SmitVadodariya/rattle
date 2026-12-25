"""Independent archived native AArch64 checked-panic readback; no stored ELF execution."""
from pathlib import Path,PurePosixPath
import hashlib,io,json,re,stat,struct,sys
from zipfile import ZipFile
def h(x):return hashlib.sha256(x).hexdigest()
def unzip(path,size,digest,length,manifest):
 raw=Path(path).read_bytes()
 assert (len(raw),h(raw))==(size,digest)
 with ZipFile(io.BytesIO(raw)) as z:
  names=z.namelist();assert len(names)==len(set(names))==length and z.testzip() is None
  for i in z.infolist():
   p=PurePosixPath(i.filename);assert not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(i.external_attr>>16)
  d={n:z.read(n) for n in names}
 hs={n:v for v,n in (s.split("  ",1) for s in d[manifest].decode().splitlines())}
 assert set(hs)==set(d)-{manifest} and all(h(d[n])==v for n,v in hs.items())
 return d
def verify(native,cross):
 n=unzip(native,757133,"d66ae5aca8d8ae85152a720397cf1b7730c4895033dfd1f5ae3cd065a6f7b083",130,"SHA256SUMS")
 c=unzip(cross,288148,"42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a",146,"input.sha256")
 cases={"original":73,"mutant":91,"overflow":-4,"relocated":-4}
 assert n["host.txt"].splitlines()[0].endswith(b"aarch64") and n["revision.txt"].strip()==b"6a747c3443ea32de8e5ac8e5d55bdfa556b47e74"
 assert n["abi.txt"]==b"pointer=8/8,size_t=8,iovec=16/0/8,scalar=1/4/8\n"
 count=0
 for name,b in n.items():
  if not name.startswith("inputs/"):continue
  k=name[7:]
  if k.endswith("-x64.stderr") or k.endswith("-x64.stdout"):
   original=k.replace("-x64.","." );mapping="checks/x64/"+original
  else:mapping=k
  assert b==c[mapping],name
  count+=1
 for case in cases:
  for t in ("rattle_lowered_main","original_leaf"):
   name=case+"-"+t+".c";assert n[name]==c[name]
 for name,key in [("panic.c","lowered-panic.c"),("generated-lp64-stream.c","generated-lp64-stream.c"),("generated-writer.c","generated-writer.c")]:assert n[name]==c[key]
 original=n["original-rattle_lowered_main.c"]
 assert n["wrong-abi-main.c"]==original.replace(b"0x400000000000055ULL",b"0x400000000000054ULL")
 result=json.loads(n["native-results.json"]);reports=0
 for prefix in ("","observe-"):
  for case,rc in cases.items():
   label=prefix+case;elf=n[label+".elf"];report=c["checks/x64/"+case+".stderr"]
   assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",elf,16)==(2,183)
   assert b"INTERP" not in n[label+".elf.info"]
   assert n[label+".stdout"]==b"" and n[label+".stderr"]==report
   assert result[label]=={"ELF_sha256":h(elf),"exit":rc,"stderr_bytes":len(report),"stderr_sha256":h(report)}
   asm=n[label+".disasm"].decode()
   def body(fn):return asm.split("<"+fn+">:\n",1)[1].split("\n\n",1)[0]
   assert re.search(r"\bstr\s+x\d+,\s*\[sp\]",body("rattle_lowered_main")) and re.search(r"\bbl\s+[0-9a-f]+\s+<original_leaf>",body("rattle_lowered_main"))
   assert re.search(r"\bldr\s+x\d+,\s*\[sp"+(r",\s*#16" if rc<0 else "")+r"\]",body("original_leaf"))
   if rc<0:assert re.search(r"\bstp\s+x29, x30, \[sp, #-16\]!",body("original_leaf"))
   assert re.search(r"\bmov\s+x8, #0x11f\b",body("rv64_linux_report")) and re.search(r"\bsvc\s+#0x0",body("rv64_linux_report"))
   assert "udf" in body("rv64_linux_panic_abort") and "brk" in body("rv64_panic_refuse")
   assert re.search(r"\bmov\s+x8, #0x40\b",body("write_linux_stdout_boundary")) and "svc" in body("write_linux_stdout_boundary")
   if rc<0:
    assert report==("panicked at build/capsule/width-"+case+".rt:"+("10" if case=="overflow" else "21")+":5:\nattempt to add with overflow\n").encode()
    assert "rattle_failed_operator_at" in body("original_leaf");reports+=1
 for label in ("closed-report-fd","full-report-fd","wrong-abi"):
  assert not(n[label+".stderr"] or n[label+".stdout"])
 assert result["wrong-ninth-argument"]=={"exit":-5,"stderr_bytes":0}
 for label in ("closed-report-fd","full-report-fd"):assert result[label]=={"exit":-4,"stderr_bytes_captured":0,"stdout_bytes":0}
 assert len(json.loads(n["refusals.json"]))==4
 return {"source_archive_members":146,"source_manifest_entries":145,"native_archive_members":130,"native_manifest_entries":129,"source_input_files_byte_exact":count,"regenerated_body_count":9,"native_direct_verdicts":8,"native_exact_reports":reports,"native_negative_wrong_ninth_sigtrap":1,"native_real_report_error_sigill":2,"typed_admission_refusals":4,"scope":"bounded original checked mixed-width caller, native AArch64 Linux; no general compiler proof"}
if __name__=="__main__":print(json.dumps(verify(*sys.argv[1:]),indent=2,sort_keys=True))
