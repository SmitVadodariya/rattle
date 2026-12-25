"""Independent archive readback: no archived executable is run. All values checked as integers."""
from pathlib import Path,PurePosixPath
from collections import Counter
import hashlib,io,json,stat,struct,sys,re
from zipfile import ZipFile
def h(b):return hashlib.sha256(b).hexdigest()
def load(path,size,sha,count,manifest,prefix=""):
 raw=Path(path).read_bytes();assert (len(raw),h(raw))==(size,sha)
 with ZipFile(io.BytesIO(raw)) as z:
  names=z.namelist();assert len(names)==len(set(names))==count and z.testzip() is None
  for item in z.infolist():
   p=PurePosixPath(item.filename)
   assert not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(item.external_attr>>16)
  data={n:z.read(n) for n in names}
 rows={}
 for line in data[manifest].decode().splitlines():
  digest,name=line.split("  ",1);assert name.startswith(prefix);name=name[len(prefix):]
  assert name not in rows and h(data[name])==digest;rows[name]=digest
 assert set(rows)==set(data)-{manifest}
 return data
def verify(arm,host,dyn,orig):
 A=load(arm,410906,"24eafb0079f78489ee6f1b3e076059381c05e74d6087b4e761afa6f9bbc7d7b5",52,"SHA256SUMS")
 H=load(host,120837,"f2f81bd6b9a1320421cb69c0ec529dc2a40c8e67bc57e09f25a3ae756b869224",50,"SHA256SUMS")
 D=load(dyn,698416,"086ebce2f71e5cbb9a8db2c0f9017db271c74e78bd6c8c7f30075487e5013bbf",302,"manifest","./")
 O=load(orig,288148,"42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a",146,"input.sha256")
 assert A["host.txt"].splitlines()[0].endswith(b"aarch64") and H["host.txt"].splitlines()[0].endswith(b"x86_64")
 assert A["revision.txt"]==H["revision.txt"]==b"4db3872f104c38bfc72107ead1945c0b1c8cb497\n"
 names=["original-add_lanes.jsonl","original-file.jsonl","original.rt","original.mir","panicking-link.rt","process.rt","panicking.rt","core-panic-typed.txt","core-mir.sha256"]
 for k in ("original","mutant","overflow","relocated"):
  names.extend([k+"-native.status",k+"-native-x64.elf","checks/x64/"+k+".stderr","checks/x64/"+k+".stdout",k+("-interpreter.status" if k in ("original","mutant") else "-interpreter-result.txt")])
 for n in names:assert A[n]==H[n]==D[n]==O[n],n
 for n in ("leaf.c","core.c"):assert A[n]==H[n]==D[n],n
 for n in ("build.py","run.py","driver.c","report.S","prior-emit.py","prior-test.py","source-receipt.json"):assert A[n]==H[n],n
 for k in ("native-cases.json","negative-argv.json","prior-host-results.json"):assert A[k]==H[k],k
 assert A["prior-host-results.json"]==D["results-host.json"]
 rows=json.loads(A["native-cases.json"]);old=json.loads(D["results-host.json"])
 assert rows[:198]==old["cases"] and len(rows)==268 and len({r["case"] for r in rows})==268 and len({tuple(r["argv"]) for r in rows})==263
 guard=Counter();rcs=Counter()
 report=O["checks/x64/overflow.stderr"].replace(b"width-overflow.rt",b"rv64-abi-orig.rt")
 assert report==b"panicked at build/capsule/rv64-abi-orig.rt:10:5:\nattempt to add with overflow\n"
 for r in rows:
  vs=[int(v,16) for v in r["argv"]];assert len(vs)==9
  total=vs[0]
  if [vs[i] for i in [1,3,5,7]]!=[129,0x80000001,255,0xffffffff]:total=0
  else:
   for j,k in enumerate((2,4,6,8),1):
    total+=vs[k]
    if total>=2**64:guard[j]+=1;break
  expected=(-4,b"",report) if total>=2**64 else (0,f"{total:016x}\n".encode(),b"")
  assert r["pass_check"] and (r["returncode"],bytes.fromhex(r["stdout"]),bytes.fromhex(r["stderr"]))==expected
  rcs[expected[0]]+=1
 assert dict(guard)=={1:24,2:27,3:18,4:10} and dict(rcs)=={0:189,-4:79}
 assert json.loads(A["negative-argv.json"])==old["rejected"] and len(old["rejected"])==8
 assert int(bytes.fromhex(rows[0]["stdout"]),16)==0x8a00000000000199 and int(bytes.fromhex(rows[1]["stdout"]),16)==0x8a0000000000019a
 assert A["original-native.status"]==b"73\n" and A["mutant-native.status"]==b"91\n" and A["original-interpreter.status"]==b"returned 73\n" and A["mutant-interpreter.status"]==b"returned 91\n"
 for data,mach in ((A,183),(H,62)):
  b=data["dynamic.elf"];assert b[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",b,18)[0]==mach
  result=json.loads(data["native-results.json"]);assert result["machine"]==mach and result["ELF_sha256"]==h(b)
  assert result["sigill"]==79 and result["normal"]==189 and result["typed_mutations_refused"]==7 and result["ABI_refusals"]==8
 assert b"INTERP" not in A["dynamic.elf.info"]
 assert re.search(rb"\bbl\s+[0-9a-f]+\s+<compiled_leaf>",A["main.disasm"]) and re.search(rb"\bstr\s+x\d+,\s*\[sp\]",A["main.disasm"])
 assert re.search(rb"\bldr\s+x\d+,\s*\[sp(?:,\s*#(?:0x)?[0-9a-f]+)?\]",A["leaf.disasm"]) and b"<rattle_failed_operator_at>" in A["leaf.disasm"]
 assert b"udf" in A["abort.disasm"] and re.search(rb"\bmov\s+x8, #0x11f\b",A["report.disasm"]) and b"svc" in A["report.disasm"]
 return {"native_arm_members":len(A),"fresh_x64_members":len(H),"prior_dynamic_members":len(D),"typed_source_archive_members":len(O),"original_compiler_inputs_exact":len(names),"runtime_vectors_cross_arch_exact":len(rows),"unique_tuples":263,"normal":189,"sigill":79,"typed_mutations_refused":7,"invalid_ABI_refusals":8,"four_actual_guard_sites":dict(guard),"original_compiler_x64_interpreter_root_witnesses":[73,91],"native_aarch64_ELF_sha256":h(A["dynamic.elf"]),"fresh_x64_ELF_sha256":h(H["dynamic.elf"]),"generated_leaf_sha256":h(A["leaf.c"])}
if __name__=="__main__":print(json.dumps(verify(*sys.argv[1:]),indent=2,sort_keys=True))
