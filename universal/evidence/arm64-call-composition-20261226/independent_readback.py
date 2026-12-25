"""Independent raw ZIP/readback of the same source closure across fresh x86-64 and native AArch64.
Never execute stored ELF files. Derive expected trace from exact producer source and check all actual output bytes.
"""
from pathlib import Path,PurePosixPath
import hashlib,io,json,stat,struct,re,sys
from zipfile import ZipFile
def h(b):return hashlib.sha256(b).hexdigest()
def archive(data,sha,count,manifest=None,prefix=""):
 assert h(data)==sha
 with ZipFile(io.BytesIO(data)) as z:
  names=z.namelist();assert len(names)==len(set(names))==count and z.testzip() is None
  for m in z.infolist():
   p=PurePosixPath(m.filename);assert not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(m.external_attr>>16)
  items={n:z.read(n) for n in names}
 if manifest:
  hashes={}
  for line in items[manifest].decode().splitlines():
   digest,n=line.split("  ",1);assert n.startswith(prefix);n=n[len(prefix):];assert n not in hashes;hashes[n]=digest
  assert set(hashes)==set(items)-{manifest} and all(h(items[n])==d for n,d in hashes.items())
 return items
def file_words(raw,k,dis):
 name=f"build/capsule/compose-{k}.rt".encode();blob=bytes([len(name)])+name+bytes(255-len(name));off=raw.find(blob)
 assert off>=0 and raw.find(blob,off+1)<0 and raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==62
 phoff=struct.unpack_from("<Q",raw,32)[0];ents,count=struct.unpack_from("<HH",raw,54);match=[]
 for i in range(count):
  t,flags,po,pa,_,size,_,_=struct.unpack_from("<IIQQQQQQ",raw,phoff+i*ents)
  if t==1 and flags==4 and po<=off and off+256<=po+size:match.append(pa+off-po)
 assert len(match)==1 and re.search(rb"\blea\w*\s+[^\n]*\(%rip\)[^\n]*#\s*"+format(match[0],"x").encode()+rb"\b",dis["difference"])
 for f,want in {"difference":[b"core::panicking::failed_operator_at"],"compose":[b"composition::difference"]*2,"main":[b"std::rt::enter_main",b"composition::compose",b"std::rt::leave_main"]}.items():
  assert re.findall(rb"\bcall\w*\s+[^\n]*<([^>]+)>",dis[f])==want
 return list(struct.unpack("<32Q",blob))
def verify(a,x,c,o):
 A=archive(Path(a).read_bytes(),"09cc6160aedb98031222452b786fb85bee03d13b0558d746c1fcd6728a5c10a3",188,"SHA256SUMS")
 X=archive(Path(x).read_bytes(),"d20abc6b4ee9804936857069b157dd72a25bc973c8f277acdf7394c0c84b8147",200,"SHA256SUMS")
 C=archive(Path(c).read_bytes(),"8b1ea4d5d68917f0a61f79f951e3bdc5262b48e26a50494bb817d1d4bc50d9a1",153,"manifest","./")
 T=archive(C["original-producer.zip"],"51704ff39138aea6e3b5b511044e7c2363641facb8afc36ce7b75eac297d8135",76)
 O=archive(Path(o).read_bytes(),"42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a",146,"input.sha256")
 assert A["revision.txt"]==X["revision.txt"]==b"1f578d667e9f197607ef96bf562eae4e43ec0cde\n"
 assert A["host.txt"].splitlines()[0].endswith(b"aarch64") and X["host.txt"].splitlines()[0].endswith(b"x86_64")
 for n in ("panicking-link.rt","panicking.rt","core-panic-typed.txt","core-mir.sha256","process.rt","authentic-enter.txt","authentic-leave.txt","generated-lp64-stream.c","generated-writer.c"):assert A[n]==X[n]==C[n]==O[n]
 assert A["core.c"]==X["core.c"]==C["core.c"]
 for n in ("build.py","run.py","aarch64-entry.S","source-receipt.json","refusals.json"):assert A[n]==X[n],n
 assert A["prior-host-results.json"]==X["prior-host-results.json"]==C["host-results.json"]
 prior=json.loads(C["host-results.json"]);N=json.loads(A["results.json"]);H=json.loads(X["results.json"]);neg=json.loads(A["refusals.json"])
 out={};fields=("difference","compose","main")
 for k in ("normal","edge","first","second"):
  for suffix in (".rt",".mir","-native.elf","-native.stdout","-native.stderr","-native.status","-interpreter-result.txt","-difference.jsonl","-compose.jsonl","-main.jsonl"):
   n=k+suffix;assert T[n]==C[n]==A[n]==X[n]
  for f in fields:assert A[k+"-"+f+".c"]==X[k+"-"+f+".c"]==C[k+"-"+f+".c"]
  af={f:A[k+"-original-"+f+".s"] for f in fields};xf={f:X[k+"-fresh-original-"+f+".s"] for f in fields}
  assert file_words(T[k+"-native.elf"],k,af)==file_words(T[k+"-native.elf"],k,xf)==json.loads(C[k+"-static.json"])==json.loads(A[k+"-static.json"])
  source=T[k+".rt"].decode();s=re.search(r"if compose\((\w+), (\w+), (\w+)\) == (\d+) \{ (\d+) \} else \{ (\d+) \}",source)
  aa,bb,cc,compare,yes,no=(int(v,0) for v in s.groups())
  def row(k,*v):return (k+" "+" ".join(f"{x:016x}" for x in v)+"\n").encode()
  trace=[row("S",0,0,0),row("C",aa,bb,cc),row("D",aa,bb,0)]
  if aa<bb:edge=1
  else:
   d=aa-bb;trace.append(row("D",d,cc,0));edge=2 if d<cc else 0
  if edge:
   rc=-4;diag=f"panicked at build/capsule/compose-{k}.rt:3:5:\nattempt to subtract with overflow\n".encode()
   assert T[k+"-native.status"]==b"132\n" and f"composition::compose at [{edge}]: a call".encode() in T[k+"-interpreter-result.txt"]
  else:
   rc=yes if aa-bb-cc==compare else no;diag=b"";trace.append(row("L",rc,0,0))
   assert T[k+"-native.status"]==f"{rc}\n".encode() and T[k+"-interpreter-result.txt"]==f"returned {rc}\n".encode()
  assert diag==T[k+"-native.stderr"] and T[k+"-native.stdout"]==b""
  assert N[k]["source_arguments"]==H[k]["source_arguments"]==prior[k]["source_arguments"]==[aa,bb,cc] and N[k]["first_failing_call"]==H[k]["first_failing_call"]==prior[k]["first_failing_call"]==edge
  results={}
  for i,obs in enumerate((False,True)):
   name=k+("-observe" if obs else "");expected=b"".join(trace)+diag if obs else diag
   for d,r,arch in ((A,N,183),(X,H,62)):
    v=r[k]["results"][i];p=prior[k]["results"][i];elf=d[name+".elf"]
    assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",elf,16)==(2,arch) and h(elf)==v["sha256"] and v["machine"]==arch and len(elf)==v["size"]
    assert b"INTERP" not in d[name+".elf.info"]
    assert (d[name+".stdout"],d[name+".stderr"],d[name+".status"])==(b"",expected,str(rc).encode()+b"\n")
    assert (v["rc"],bytes.fromhex(v["stdout"]),bytes.fromhex(v["stderr"]))==(rc,b"",expected)
    assert all(v[j]==p[j] for j in ("observed","argv","rc","stdout","stderr"))
   comp=A[name+".compose"];main=A[name+".main"];leaf=A[name+".difference"];entry=A[name+".entry"]
   assert len(re.findall(rb"\bbl\s+[0-9a-f]+\s+<original_difference>",comp))==2
   for f in (b"original_compose",b"rv64_stream_start",b"rv64_stream_leave"):assert re.search(rb"\bbl\s+[0-9a-f]+\s+<"+f+rb">",main)
   assert b"rattle_failed_operator_at" in leaf and re.search(rb"\bbl\s+[0-9a-f]+\s+<rattle_lowered_main>",entry)
   assert (b"trace_row" in comp)==obs and b"udf" in A[name+".abort"] and b"svc" in A[name+".report"]
   results[name]={"native_arm_sha256":N[k]["results"][i]["sha256"],"fresh_x64_sha256":H[k]["results"][i]["sha256"],"rc":rc,"stderr_bytes":len(expected)}
  assert neg[k]["refused_typed_mutations"]==11
  out[k]={"arguments":[aa,bb,cc],"first_failing_call":edge,"runs":results}
 assert [out[k]["first_failing_call"] for k in ("normal","edge","first","second")]==[0,0,1,2]
 return {"native_arm64_members":len(A),"fresh_x64_members":len(X),"prior_cross_members":len(C),"original_compiler_members":len(T),"original_core_members":len(O),"original_source_input_files_byte_exact":40,"typed_function_packets":12,"regenerated_source_functions":12,"native_primary_roots":4,"native_observer_roots":4,"typed_refusal_observations":44,"fresh_x86_exact_runtime_rows":8,"outcomes":out}
if __name__=="__main__":print(json.dumps(verify(*sys.argv[1:]),indent=2,sort_keys=True))
