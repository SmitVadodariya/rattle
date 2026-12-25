"""Independent readback of exact original producer, archived x64, fresh x64 and native AArch64.
Checks all output bytes, signals, original root decisions, input/static provenance and machine code receipts without executing archived ELF.
"""
from pathlib import Path,PurePosixPath
from collections import Counter
import hashlib,io,json,stat,struct,re,sys
from zipfile import ZipFile
def h(b):return hashlib.sha256(b).hexdigest()
def archive(data,sha,count,manifest=None,prefix=""):
 assert h(data)==sha
 with ZipFile(io.BytesIO(data)) as z:
  names=z.namelist();assert len(names)==len(set(names))==count and z.testzip() is None
  for i in z.infolist():
   p=PurePosixPath(i.filename);assert not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(i.external_attr>>16)
  d={n:z.read(n) for n in names}
 if manifest:
  rows={}
  for line in d[manifest].decode().splitlines():
   digest,n=line.split("  ",1);assert n.startswith(prefix);n=n[len(prefix):];assert n not in rows;rows[n]=digest
  assert set(rows)==set(d)-{manifest} and all(h(d[n])==v for n,v in rows.items())
 return d
def static(raw,k,dump):
 p=f"build/capsule/subtract-{k}.rt".encode();needle=bytes([len(p)])+p+bytes(255-len(p));off=raw.find(needle)
 assert off>=0 and raw.find(needle,off+1)<0 and raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==62
 phoff=struct.unpack_from("<Q",raw,32)[0];ents,count=struct.unpack_from("<HH",raw,54);addr=[]
 for i in range(count):
  t,flags,fo,va,_,size,_,_=struct.unpack_from("<IIQQQQQQ",raw,phoff+i*ents)
  if t==1 and flags==4 and fo<=off and off+256<=fo+size:addr.append(va+off-fo)
 assert len(addr)==1
 assert re.search(rb"\blea\w*\s+[^\n]*\(%rip\)[^\n]*#\s*"+format(addr[0],"x").encode()+rb"\b",dump) and b"core::panicking::failed_operator_at>" in dump
 return list(struct.unpack("<32Q",needle))
def verify(a,x,c,o):
 A=archive(Path(a).read_bytes(),"8e199fe06aa6d03c6ebd51fbfddcd4f4ae7a8ca9bea5da5db3aa52dae1f652db",68,"SHA256SUMS")
 X=archive(Path(x).read_bytes(),"660565fe1a74d863efc616275aa0d6d292e39abf699754bd4906cb87eec203d3",66,"SHA256SUMS")
 C=archive(Path(c).read_bytes(),"36ef6cc6d12643579ae0b7e70c70763a70100b99cacdbeef948d0ec32200798e",55,"manifest","./")
 T=archive(C["typed.zip"],"e4e753d8dd04bda01d889d4ba121963ce84dd4fb6b1e53bd74c5219b2acc255a",48)
 O=archive(Path(o).read_bytes(),"42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a",146,"input.sha256")
 assert A["revision.txt"]==X["revision.txt"]==b"8803c4246aa215a52a371345c1ed6a1a12b79193\n"
 assert A["host.txt"].splitlines()[0].endswith(b"aarch64") and X["host.txt"].splitlines()[0].endswith(b"x86_64")
 assert A["prior-x64-results.json"]==X["prior-x64-results.json"]==C["sub-host.json"]
 for n in ("panicking-link.rt","panicking.rt","core-panic-typed.txt","core-mir.sha256","process.rt"):assert A[n]==X[n]==C[n]==O[n]
 for n in ("generated-lp64-stream.c","generated-writer.c","authentic-enter.txt","authentic-leave.txt"):assert A[n]==X[n]==O[n]
 for n in ("entry.c","report.S","build.py","run.py","source-receipt.json","refusals.json"):assert A[n]==X[n]
 assert A["core.c"]==X["core.c"]==C["core.c"]
 R=json.loads(A["results.json"]);F=json.loads(X["results.json"]);prior=json.loads(C["sub-host.json"]);neg=json.loads(A["refusals.json"]);out={}
 for k in ("ok","under"):
  for suffix in (".rt",".mir","-native.elf","-native.stdout","-native.stderr","-native.status","-interpreter-result.txt","-subtract.jsonl","-main.jsonl"):
   n=k+suffix;assert T[n]==A[n]==X[n]==C[n]
  assert A[k+"-sub.c"]==X[k+"-sub.c"]==C[k+"-sub.c"] and A[k+"-root.c"]==X[k+"-root.c"]
  words=static(T[k+"-native.elf"],k,X[k+"-fresh-x64-disassembly.txt"])
  assert words==static(T[k+"-native.elf"],k,A[k+"-x64-disassembly.txt"])==json.loads(A[k+"-static.json"])==json.loads(C[k+"-static.json"])
  assert R[k]["rows"]==F[k]["rows"] and R[k]["rows"][:147]==prior[k]["cases"]
  assert len(R[k]["rows"])==len({tuple(v["argv"]) for v in R[k]["rows"]})==177
  err=T["under-native.stderr"].replace(b"subtract-under.rt",("subtract-"+k+".rt").encode())
  assert err==("panicked at build/capsule/subtract-"+k+".rt:3:5:\nattempt to subtract with overflow\n").encode()
  number=Counter()
  for r in R[k]["rows"]:
   aa,bb=(int(v,16) for v in r["argv"]);assert 0<=aa<2**64 and 0<=bb<2**64
   exp=(0,f"{aa-bb:016x}\n".encode(),b"") if aa>=bb else (-4,b"",err)
   assert (r["rc"],bytes.fromhex(r["stdout"]),bytes.fromhex(r["stderr"]))==exp;number[exp[0]]+=1
  assert dict(number)=={0:94,-4:83}
  assert R[k]["invalid"]==F[k]["invalid"] and len(R[k]["invalid"])==8 and all(q["rc"]==126 and q["stdout"]==q["stderr"]=="" for q in R[k]["invalid"])
  assert R[k]["original_root"]==F[k]["original_root"]=={"rc":67 if k=="ok" else -4,"stdout":"","stderr":T[k+"-native.stderr"].hex()}
  assert T[k+"-native.status"]==(b"67\n" if k=="ok" else b"132\n")
  assert T[k+"-interpreter-result.txt"]==b"returned 67\n" if k=="ok" else T[k+"-interpreter-result.txt"].startswith(b"aborted: UserAbort\n")
  assert neg[k]["leaf_mutations_refused"]==8 and neg[k]["root_mutations_refused"]==4
  for d,res,mach in ((A,R,183),(X,F,62)):
   e=d[k+".elf"];assert e[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",e,18)[0]==mach and h(e)==res[k]["ELF_sha256"] and res[k]["machine"]==mach
  leaf=A[k+"-leaf.disasm"];root=A[k+"-root.disasm"]
  assert re.search(rb"\bb\.(?:cc|lo|cs|hs)\s",leaf) and b"rattle_failed_operator_at" in leaf and re.search(rb"\bsub\s+x\d+, x\d+, x\d+",leaf)
  for fn in (b"typed_subtract",b"rv64_stream_start",b"rv64_stream_leave"):
   assert re.search(rb"\bbl\s+[0-9a-f]+\s+<"+fn+rb">",root)
  assert b"udf" in A[k+"-abort.disasm"] and b"svc" in A[k+"-report.disasm"] and re.search(rb"\bmov\s+x8, #0x11f\b",A[k+"-report.disasm"])
  out[k]={"native_arm_ELF_sha256":R[k]["ELF_sha256"],"fresh_x64_ELF_sha256":F[k]["ELF_sha256"],"dynamic_rows":177,"normal":94,"SIGILL":83,"root":R[k]["original_root"],"invalid_ABI":8,"typed_leaf_negatives":8,"typed_root_negatives":4}
 return {"native_members":len(A),"fresh_x64_members":len(X),"original_producer_members":len(T),"prior_cross_members":len(C),"original_core_archive_members":len(O),"original_source_inputs_exact":18,"actual_cross_arch_dynamic_matches":354,"original_root_matches":2,"distinct_pairs_per_image":177,"actual_normal_results":188,"actual_underflow_SIGILL":166,"prior_x64_runtime_pairs":294,"typed_leaf_refusals":16,"typed_root_refusals":8,"ABI_refusals":16,"targets":out}
if __name__=="__main__":print(json.dumps(verify(*sys.argv[1:]),indent=2,sort_keys=True))
