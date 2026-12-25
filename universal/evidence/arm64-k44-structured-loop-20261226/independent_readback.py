"""Independent K44 archive readback; original source mathematical oracle, native execution traces.
No stored binary or generator is executed here."""
from pathlib import Path,PurePosixPath
from collections import Counter
import hashlib,io,json,re,stat,struct,sys
from zipfile import ZipFile
def h(b):return hashlib.sha256(b).hexdigest()
def load(raw,sha,count,manifest,prefix="",extra=()):
 assert h(raw)==sha
 with ZipFile(io.BytesIO(raw)) as z:
  ns=z.namelist();assert len(ns)==len(set(ns))==count and z.testzip() is None
  for i in z.infolist():
   p=PurePosixPath(i.filename);assert not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(i.external_attr>>16)
  d={n:z.read(n) for n in ns}
 hs={}
 for line in d[manifest].decode().splitlines():
  v,n=line.split("  ",1);assert n.startswith(prefix);n=n[len(prefix):];assert n not in hs;hs[n]=v
 assert set(hs)==set(d)-{manifest,*extra} and all(h(d[n])==v for n,v in hs.items())
 return d
def oracle(k):
 events=[]
 def row(name,*v):events.append(name.encode()+b" "+b" ".join(f"{n:016x}".encode() for n in v)+b"\n")
 def mix(a,b):return 3*a+5*b if a<b else 7*a+11*b
 def call(a,b):
  val=mix(a,b);assert 0<=a<=255 and 0<=b<=65535 and 0<=val<=65535;row("H",a,b,val);return val
 def finish(code):
  row("R",code,0,0);return code,b"".join(events),Counter(e[:1] for e in events)
 row("S",0,0,0)
 for a in range(257):
  row("T",1,0,0)
  if a==256:row("X",0,1,0);break
  for b in range(18):
   row("T",3,0,0)
   if b==17:row("X",0 if k=="wrong-exit" else 2,1,0);break
   v=call(b,a) if k=="swapped" else call(a,b)
   if v!=mix(a,b):return finish(4)
  if k=="wrong-exit":break
  if call(a,513)!=3*a+2565:return finish(8)
 if call(2,513)!=(2572 if k=="wrong_high" else 2571):return finish(5)
 if call(255,3)!=1818:return finish(6)
 return finish(33)
def backedges(text):
 result=[]
 for line in text.splitlines():
  f=line.strip().split("\t")
  if len(f)<3:continue
  address_match=re.match(r"([0-9a-f]+):",f[0]);op=f[2].strip()
  if not address_match or not re.fullmatch(r"b(?:\.[a-z]+)?|cbn?z|tbn?z",op):continue
  dest=re.search(r"([0-9a-f]+)\s+<rattle_lowered_main(?:\+0x[0-9a-f]+)?>",line)
  if dest and int(dest[1],16)<int(address_match[1],16):result.append(address_match[1])
 return result
def same_linked_image(a,b):
 assert len(a)==len(b) and a[:64]==b[:64]
 if a==b:return True
 phoff=struct.unpack_from("<Q",a,32)[0];ents,count=struct.unpack_from("<HH",a,54)
 assert a[phoff:phoff+ents*count]==b[phoff:phoff+ents*count]
 for j in range(count):
  t,fl,off,va,pa,sz,mem,align=struct.unpack_from("<IIQQQQQQ",a,phoff+j*ents)
  if t==1:assert a[off:off+sz]==b[off:off+sz]
 shoff=struct.unpack_from("<Q",a,40)[0];ent,ct,sti=struct.unpack_from("<HHH",a,58);secs=[struct.unpack_from("<IIQQQQIIQQ",a,shoff+j*ent) for j in range(ct)]
 assert a[shoff:shoff+ent*ct]==b[shoff:shoff+ent*ct]
 names=a[secs[sti][4]:secs[sti][4]+secs[sti][5]]
 strtab=[s for s in secs if names[s[0]:].split(b"\x00")[0]==b".strtab"]
 assert len(strtab)==1 and not(strtab[0][2]&2)
 off,sz=strtab[0][4:6]
 assert a[:off]==b[:off] and a[off+sz:]==b[off+sz:]
 def normalize(x):return re.sub(rb"(?<=\x00)cc[A-Za-z0-9]{6}\.o(?=\x00)",b"ccXXXXXX.o",x)
 assert normalize(a[off:off+sz])==normalize(b[off:off+sz])
 return True
def verify(a,x,c,old_a,old_x):
 A=load(Path(a).read_bytes(),"f3f2c9c535b1757839f76be710a2a6c34e380e2f3e1a2461f067aba324d7e120",137,"SHA256SUMS")
 X=load(Path(x).read_bytes(),"173fbf3cafe09db4af21772d48c83a884813955de138d83faf6d23049aadc151",144,"SHA256SUMS")
 oldA=load(Path(old_a).read_bytes(),"acc9b4457582c8196ef6451ebaa3a340292dbc6b2378ff5dd7bd54ab825400d0",131,"SHA256SUMS")
 oldX=load(Path(old_x).read_bytes(),"5a3515b52f8311da5014ae61aab6f75cc656a492fde5678c5ee7438f03e36904",138,"SHA256SUMS")
 assert oldA["revision.txt"]==oldX["revision.txt"]==b"283b86c2cdd1322fb232db19b8ef13bef285471d\n"
 C=load(Path(c).read_bytes(),"b1f82869fd82a8393d70daeb3f0f3f54f6199fd9524886cff4273f4e409df8f6",112,"manifest","./")
 O=load(C["original-k44.zip"],"516a2e5f5837041d76648ebe677fff86efc0e5a6d0b347cf97a0782a23c4c889",96,"SHA256SUMS",extra=("terminal.tsv",))
 assert A["revision.txt"]==X["revision.txt"]==b"f1ae17c223344746a56e9cc8697f307275c8928c\n"
 assert A["host.txt"].splitlines()[0].endswith(b"aarch64") and X["host.txt"].splitlines()[0].endswith(b"x86_64")
 assert O["terminal.tsv"]==b"complete\t0\n" and A["original-terminal.tsv"]==X["original-terminal.tsv"]==O["terminal.tsv"]
 for k,n in (("original-gate.json","gate.json"),("source-reader.rt","reader.rt"),("original-manifest.txt","SHA256SUMS")):assert A[k]==X[k]==C[k]==O[n]
 for n in ("build.py","run.py","aarch64-entry.S","source-receipt.json","refusals.json"):assert A[n]==X[n]
 count=0;gate=json.loads(O["gate.json"]);negative=json.loads(A["refusals.json"])
 for k in ("helper","exact","swapped","wrong_high"):
  g=gate["helper"] if k=="helper" else gate["cases"][k]
  for suffix,key in ((".rt","source"),(".mir","mir"),(".jsonl","typed")):assert h(O[k+suffix])==g[key]
  assert json.loads(O[k+".jsonl"].splitlines()[0])["target_authorized"] is False
  names=[k+s for s in (".rt",".mir",".jsonl",".status",".stderr")]
  if k!="helper":names +=[k+s for s in (".native.elf",".native.status",".native.out",".native.err",".interp.status",".interp.out",".interp.err")]
  for n in names:assert A[n]==X[n]==C[n]==O[n];count+=1
  assert A[k+".c"]==X[k+".c"]==C[k+".c"]
  assert negative[k]["rejected_typed_mutations"]==(4 if k=="helper" else 11)
 assert count==41
 for k in ("exact","swapped","wrong_high"):
  assert A[k+".status"]==X[k+".status"]==O[k+".status"]==b"0\n"
  assert oldA[k+".status"]==oldX[k+".status"]==A[k+".execution.status"]==X[k+".execution.status"]!=O[k+".status"]
 assert b"if x < b { x * 3u16 + b * 5u16 } else { x * 7u16 + b * 11u16 }" in O["helper.rt"]
 exact=O["exact.rt"]
 assert all(v in exact for v in [b"while a < 256u16",b"while b < 17u16",b"b += 1u16",b"a += 1u16",b"mixlib::mix(2u8, 513u16) != 2571u16",b"mixlib::mix(255u8, 3u16) != 1818u16"])
 assert O["swapped.rt"]==exact.replace(b"mixlib::mix(a as u8, b)",b"mixlib::mix(b as u8, a)") and O["wrong_high.rt"]==exact.replace(b"2571u16",b"2572u16")
 assert A["wrong-exit.c"]==X["wrong-exit.c"]==A["exact.c"].replace(b"TRACE('X',2,1,0);\ngoto block_2;",b"TRACE('X',0,1,0);\ngoto block_0;")
 N=json.loads(A["results.json"]);H=json.loads(X["results.json"]);P=json.loads(C["host-results.json"]);results={}
 for k in ("exact","swapped","wrong_high","wrong-exit"):
  rc,trace,counters=oracle(k);counts=dict(helper_calls=counters[b"H"],loop_headers=counters[b"T"],structured_exits=counters[b"X"])
  assert N[k]["counters"]==H[k]["counters"]==counts
  if k!="wrong-exit":
   assert P[k]["counters"]==counts and O[k+".native.status"]==f"{rc}\n".encode() and O[k+".interp.status"]==f"returned {rc}\n".encode()
   assert O[k+".native.out"]==O[k+".native.err"]==O[k+".interp.out"]==O[k+".interp.err"]==b""
   for f,sym in (("root",b"listall::main"),("helper",b"mixlib::mix")):
    for s in (A[k+"-original-"+f+".s"],X[k+"-fresh-original-"+f+".s"]):
     assert b"<"+sym+b">" in s
     assert re.findall(rb"\bcall\w*\s+[^\n]*<([^>]+)>",s)==([b"mixlib::mix"]*4 if f=="root" else [])
  for i,obs in enumerate((True,) if k=="wrong-exit" else (False,True)):
   n=k+("-observe" if obs else "");want=trace if obs else b""
   for d,r,mach in ((A,N,183),(X,H,62)):
    b=d[n+".elf"];v=r[k]["results"][i]
    assert b[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",b,16)==(2,mach) and h(b)==v["sha256"] and v["machine"]==mach and len(b)==v["size"] and b"INTERP" not in d[n+".elf.info"]
    assert (d[n+".execution.stdout"],d[n+".execution.stderr"],d[n+".execution.status"])==(b"",want,f"{rc}\n".encode())
    assert (v["rc"],v["stdout"],v["stderr_sha256"],v["stderr_length"])==(rc,"",h(want),len(want))
    if k!="wrong-exit":
     assert all(v[q]==P[k]["results"][i][q] for q in ("observed","argv","rc","stdout","stderr_sha256","stderr_length"))
     assert want==C[k+"-host"+("-observe" if obs else "")+".stderr"]
   for now,old in ((A,oldA),(X,oldX)):
    assert same_linked_image(now[n+".elf"],old[n+".elf"]) and now[n+".execution.stdout"]==old[n+".stdout"] and now[n+".execution.stderr"]==old[n+".stderr"] and now[n+".execution.status"]==old[n+".status"]
   main=A[n+".main"].decode();entry=A[n+".entry"].decode()
   if k!="wrong-exit":
    assert len(re.findall(r"\bbl\s+[0-9a-f]+\s+<original_mix>",main))==4
    assert len(backedges(main))>=2
   assert re.search(r"\bbl\s+[0-9a-f]+\s+<rattle_lowered_main>",entry)
   assert ("trace_row" in main)==obs
  results[k]={"return":rc,"counts":counts,"observer_sha256":h(trace),"observer_bytes":len(trace)}
 assert results["wrong-exit"]["return"]==results["exact"]["return"]==33 and results["wrong-exit"]["counts"]=={"helper_calls":19,"loop_headers":19,"structured_exits":1} and results["wrong-exit"]["observer_sha256"]!=results["exact"]["observer_sha256"]
 assert len(results)==4 and [results[k]["return"] for k in ("exact","swapped","wrong_high")]==[33,4,5]
 return {"original_source_input_files":count,"original_producer_members":len(O),"prior_cross_members":len(C),"native_arm_members":len(A),"fresh_x64_members":len(X),"native_primary_original":3,"native_observer_original":3,"negative_typed_observations":37,"actual_wrong_exit_control":1,"actual_fresh_x64_matching_ELFs":7,"initial_native_rejected_receipt_members":len(oldA),"initial_x64_rejected_receipt_members":len(oldX),"original_exporter_statuses_preserved_after_receipt_fix":3,"exact_loadable_ELF_segments_across_receipt_repair":14,"only_nonloaded_GCC_temp_object_names_changed":True,"outcomes":results}
if __name__=="__main__":print(json.dumps(verify(*sys.argv[1:]),indent=2,sort_keys=True))
