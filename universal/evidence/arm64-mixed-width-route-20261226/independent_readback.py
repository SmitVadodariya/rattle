"""Audit raw native AArch64 and fresh x64 roots, observers and separate ABI control.
No stored executable is run. Derive original behavior and widening control from source and independent arithmetic.
"""
from pathlib import Path,PurePosixPath
import hashlib,io,json,stat,struct,re,sys
from collections import Counter
from zipfile import ZipFile
def h(b):return hashlib.sha256(b).hexdigest()
def load(data,sha,count,manifest=None,prefix=""):
 assert h(data)==sha
 with ZipFile(io.BytesIO(data)) as z:
  ns=z.namelist();assert len(ns)==len(set(ns))==count and z.testzip() is None
  for m in z.infolist():
   p=PurePosixPath(m.filename);assert not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(m.external_attr>>16)
  items={n:z.read(n) for n in ns}
 if manifest:
  hs={}
  for r in items[manifest].decode().splitlines():
   digest,n=r.split("  ",1);assert n.startswith(prefix);n=n[len(prefix):];assert n not in hs;hs[n]=digest
  assert set(hs)==set(items)-{manifest} and all(h(items[n])==s for n,s in hs.items())
 return items
FUN=("checked_add","checked_sub","route","main")
KS=("addok","addfail","subok","subfail","tag2","tag255")
def words(raw,k,dis):
 p=f"build/capsule/route-{k}.rt".encode();blob=bytes([len(p)])+p+bytes(255-len(p));off=raw.find(blob)
 assert off>=0 and raw.find(blob,off+1)<0 and raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==62
 phoff=struct.unpack_from("<Q",raw,32)[0];ents,count=struct.unpack_from("<HH",raw,54);va=[]
 for i in range(count):
  typ,flags,po,pv,_,size,_,_=struct.unpack_from("<IIQQQQQQ",raw,phoff+i*ents)
  if typ==1 and flags==4 and po<=off and off+256<=po+size:va.append(pv+off-po)
 assert len(va)==1
 for f in ("checked_add","checked_sub"):assert re.search(rb"\blea\w*\s+[^\n]*\(%rip\)[^\n]*#\s*"+format(va[0],"x").encode()+rb"\b",dis[f])
 for f,want in {"checked_add":[b"core::panicking::failed_operator_at"],"checked_sub":[b"core::panicking::failed_operator_at"],"route":[b"route_fixture::checked_add",b"route_fixture::checked_sub"],"main":[b"std::rt::enter_main",b"route_fixture::route",b"std::rt::leave_main"]}.items():
  assert re.findall(rb"\bcall\w*\s+[^\n]*<([^>]+)>",dis[f])==want
 return list(struct.unpack("<32Q",blob))
def classify(a,b,tag):
 if tag==0:
  v=a+b;return v,("add",3) if v>=2**64 else None
 if tag==1:
  v=a-b;return v,("subtract",6) if v<0 else None
 return b,None
def report(k,kind,line):return f"panicked at build/capsule/route-{k}.rt:{line}:5:\nattempt to {kind} with overflow\n".encode()
def verify(a,x,c,o,f):
 A=load(Path(a).read_bytes(),"92d7178d31c1fcc571e17cb39a9329f8230e481a168b6a69f15414bb59189986",306,"SHA256SUMS")
 X=load(Path(x).read_bytes(),"9050c3484ac3da12bf95bfb9c815ef8c2e997b2b2d623e6d56f7032f6bc91539",330,"SHA256SUMS")
 C=load(Path(c).read_bytes(),"6bc8c42e937e1d1abb82760f073774ffd3f8ad18494de7b6a132344f9ba6b9ba",245,"manifest","./")
 T=load(C["original-producer.zip"],"eb4be1f933bfb91ce29f82f4fd3675a34c57288d205de89c65cb34d74475a758",108)
 O=load(Path(o).read_bytes(),"42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a",146,"input.sha256")
 F=load(Path(f).read_bytes(),"2f640cca8eb50f1bbd79599bbe5d4d84f196a3e35a11d9877b7a43db65001ca1",35)
 assert A["first-producer-terminal.tsv"]==X["first-producer-terminal.tsv"]==F["terminal.tsv"]==b"compile-original-mixed-width-nested-branch\t2\n"
 assert A["revision.txt"]==X["revision.txt"]==b"52d058627114b68abbcf5b55bfc41f9d6d79795f\n"
 assert A["host.txt"].splitlines()[0].endswith(b"aarch64") and X["host.txt"].splitlines()[0].endswith(b"x86_64")
 for n in ("panicking-link.rt","panicking.rt","core-panic-typed.txt","core-mir.sha256","process.rt","authentic-enter.txt","authentic-leave.txt","generated-lp64-stream.c","generated-writer.c"):assert A[n]==X[n]==C[n]==O[n]
 assert A["core.c"]==X["core.c"]==C["core.c"]
 for n in ("build.py","run.py","aarch64-entry.S","abi-probe.c","abi-probe.S","probe-report.S","source-receipt.json","refusals.json"):assert A[n]==X[n]
 assert A["prior-host-results.json"]==X["prior-host-results.json"]==C["host-results.json"]
 prior=json.loads(C["host-results.json"]);N=json.loads(A["results.json"]);H=json.loads(X["results.json"]);neg=json.loads(A["refusals.json"])
 out={}
 def row(k,*v):return (k+" "+" ".join(f"{x:016x}" for x in v)+"\n").encode()
 for k in KS:
  for suffix in (".rt",".mir","-native.elf","-native.stdout","-native.stderr","-native.status","-interpreter-result.txt","-checked_add.jsonl","-checked_sub.jsonl","-route.jsonl","-main.jsonl"):
   n=k+suffix;assert T[n]==C[n]==A[n]==X[n]
  for f in FUN:assert A[k+"-"+f+".c"]==X[k+"-"+f+".c"]==C[k+"-"+f+".c"]
  dis={f:A[k+"-original-"+f+".s"] for f in FUN};fresh={f:X[k+"-fresh-original-"+f+".s"] for f in FUN}
  assert words(T[k+"-native.elf"],k,dis)==words(T[k+"-native.elf"],k,fresh)==json.loads(A[k+"-static.json"])==json.loads(C[k+"-static.json"])
  m=re.search(r"if route\((\w+), (\w+), (\w+)\) == (\w+) \{ (\d+) \} else \{ (\d+) \}",T[k+".rt"].decode())
  a,b,t,c,yes,no=(int(v,0) for v in m.groups());assert 0<=a<2**64 and 0<=b<2**32 and 0<=t<256
  v,failure=classify(a,b,t);trace=row("S",0,0,0)+row("R",a,b,t)
  if t in (0,1):trace+=row("A" if t==0 else "B",a,b,0)
  if failure:
   kind,line=failure;rc=-4;diag=report(k,kind,line)
   assert T[k+"-native.status"]==b"132\n" and T[k+"-interpreter-result.txt"].startswith(b"aborted: UserAbort\n")
   assert b"route_fixture::"+(b"checked_add" if kind=="add" else b"checked_sub") in T[k+"-interpreter-result.txt"]
  else:
   rc=yes if v==c else no;diag=b"";trace+=row("L",rc,0,0)
   assert T[k+"-native.status"]==f"{rc}\n".encode() and T[k+"-interpreter-result.txt"]==f"returned {rc}\n".encode()
  assert T[k+"-native.stderr"]==diag and not T[k+"-native.stdout"]
  assert N[k]["source_arguments"]==H[k]["source_arguments"]==prior[k]["source_arguments"]==[a,b,t]
  assert N[k]["checked_failure"]==H[k]["checked_failure"]==prior[k]["checked_failure"]==(failure[0] if failure else None)
  for obs in (False,True):
   n=k+("-observe" if obs else "");want=trace+diag if obs else diag
   for data,res,mach in ((A,N,183),(X,H,62)):
    r=res[k]["results"][int(obs)];elf=data[n+".elf"];old=prior[k]["results"][int(obs)]
    assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",elf,16)==(2,mach) and h(elf)==r["sha256"] and len(elf)==r["size"] and r["machine"]==mach
    assert b"INTERP" not in data[n+".elf.info"]
    assert (data[n+".stdout"],data[n+".stderr"],data[n+".status"])==(b"",want,f"{rc}\n".encode())
    assert (r["rc"],bytes.fromhex(r["stdout"]),bytes.fromhex(r["stderr"]))==(rc,b"",want)
    assert all(r[j]==old[j] for j in ("observed","argv","rc","stdout","stderr"))
   route=A[n+".route"];root=A[n+".main"]
   for name in (b"original_checked_add",b"original_checked_sub"):assert len(re.findall(rb"\bbl\s+[0-9a-f]+\s+<"+name+rb">",route))==1
   for name in (b"original_route",b"rv64_stream_start",b"rv64_stream_leave"):assert re.search(rb"\bbl\s+[0-9a-f]+\s+<"+name+rb">",root)
   assert (b"trace_row" in route)==obs and b"udf" in A[n+".abort"] and b"svc" in A[n+".report"]
   for f in ("checked_add","checked_sub"):assert b"rattle_failed_operator_at" in A[n+"."+f]
  assert neg[k]["refused_typed_mutations"]==16
  out[k]={"source_arguments":[a,b,t],"primary_return":rc,"checked_failure":failure[0] if failure else None}
 PA=json.loads(A["probe-results.json"]);PX=json.loads(X["probe-results.json"])
 assert len(PA["rows"])==160 and PA["rows"]==PX["rows"]
 for d,r,mach in ((A,PA,183),(X,PX,62)):
  elf=d["abi-probe.elf"];assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",elf,18)[0]==mach and r["machine"]==mach and h(elf)==r["ELF_sha256"]
 wrapper=A["abi-probe.wrapper"]
 assert re.search(rb"\bbl\s+[0-9a-f]+\s+<original_route>",wrapper) and not re.search(rb"\b(?:and|uxtb|uxtw|sxtb|sxtw|mov)\s+[wx][12],",wrapper)
 count=Counter();pairs={}
 for r in PA["rows"]:
  a,b,t=(int(v,16) for v in r["argv"]);narrow=(a,b&0xffffffff,t&0xff);assert r["narrow_arguments"]==list(narrow)
  dirty=r["noncanonical_upper_bits"];assert b==(narrow[1]|(0xdeadbeef00000000 if dirty else 0)) and t==(narrow[2]|(0xaaaabbbbccccdd00 if dirty else 0))
  v,failure=classify(*narrow);expected=(-4,b"",report("addok",*failure)) if failure else (0,f"{v:016x}\n".encode(),b"")
  assert (r["rc"],bytes.fromhex(r["stdout"]),bytes.fromhex(r["stderr"]))==expected
  key=tuple(narrow);pairs.setdefault(key,set()).add(dirty);count[r["rc"]]+=1
 assert len(pairs)==80 and all(v=={True,False} for v in pairs.values()) and dict(count)=={0:144,-4:16}
 assert [out[k]["primary_return"] for k in KS]==[81,-4,83,-4,85,86]
 return {"native_members":len(A),"fresh_x64_members":len(X),"prior_cross_members":len(C),"original_producer_members":len(T),"first_failed_producer_members":len(F),"first_producer_terminal_status":2,"original_core_members":len(O),"exact_original_source_inputs":66,"actual_typed_function_packets":24,"source_roots":6,"native_primary_roots":6,"native_observer_roots":6,"typed_refusal_observations":96,"dynamic_abi_probe_runtime_rows":160,"canonical_dirty_pairs":80,"ABI_normal":144,"ABI_SIGILL":16,"native_ABI_ELF_sha256":PA["ELF_sha256"],"fresh_x64_ABI_ELF_sha256":PX["ELF_sha256"],"outcomes":out}
if __name__=="__main__":print(json.dumps(verify(*sys.argv[1:]),indent=2,sort_keys=True))
