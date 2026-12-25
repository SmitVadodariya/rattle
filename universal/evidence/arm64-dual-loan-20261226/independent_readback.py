"""Independent byte readback. Does not run stored code or an ELF."""
import sys,hashlib,json,io,struct,re,csv
from pathlib import Path
from zipfile import ZipFile
def h(b):return hashlib.sha256(b).hexdigest()
def verify(archive):
 raw=archive.read_bytes()
 assert len(raw)==34017 and h(raw)=="77b7cd5312a3e616af8fdcdecb971dac34b100f0be249c45bbc19b12231c1bec"
 with ZipFile(io.BytesIO(raw)) as z:
  names=z.namelist();assert len(names)==len(set(names))==31 and not any("/" in n for n in names) and z.testzip() is None
  d={n:z.read(n) for n in names}
 hashes={n:s for s,n in (x.split("  ",1) for x in d["SHA256SUMS"].decode().splitlines())}
 assert set(hashes)==set(d)-{"SHA256SUMS"} and all(h(d[n])==s for n,s in hashes.items())
 assert d["revision.txt"].strip()==b"742a14766681aaffe4cdb1f9ac6f20d65f00fcac" and d["host.txt"].splitlines()[0].endswith(b"aarch64")
 assert d["geometry.txt"]==b"pointer=8/8 option=2/1 tag=0 payload=1 trace=32 addrs=8 before=24\n"
 assert d["native.status"]==b"0\n" and not(d["native.stderr"] or d["missing-call.stderr"])
 assert d["native-oracle.tsv"]==b"exact\t27\treturned 27\nwrong\t2\treturned 2\n"
 ps=json.loads(d["pins.json"])
 assert all(h(d[n])==ps[k] for n,k in [("source.rt","source_sha256"),("source.mir","MIR_sha256"),("lent.jsonl","caller_packet"),("change.jsonl","callee_packet")])
 source=d["source.rt"].decode();assert "Some(1)" in source
 def rows(n):return list(csv.reader(io.StringIO(d[n].decode())))
 normal=rows("actual.csv");broken=rows("missing-call.csv")
 assert normal==rows("expected.csv") and len(normal)==len(broken)==257
 for i,(a,b) in enumerate(zip(normal,broken,strict=True)):
  v=256-i; tag=int(v>0); byte=max(0,v-1);st=tag | (byte<<8)
  assert list(map(int,a))==[v,tag,byte,1,1,1,1,2,1,st,257]
  assert list(map(int,b))==[v,tag,byte,1,1,1,1,1,0,st,0]
  # Final return observation is identical even when the second source call is gone.
  assert a[3:7]==b[3:7]
 for n in ("checked","missing-call"):
  assert d[n+".elf"][:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",d[n+".elf"],16)==(2,183)
  asm=d[n+".objdump"].decode()
  for fn in ("plain_target","observed_target"):
   body=asm.split("<"+fn+">:\n",1)[1].split("\n\n",1)[0]
   assert len(re.findall(r"\bbl\s+[0-9a-f]+\s+<"+fn+r"_change>",body))==(1 if n=="missing-call" and fn=="observed_target" else 2)
 assert len(json.loads(d["admission-rejections.json"]))==4
 return {"archive_bytes":len(raw),"archive_sha256":h(raw),"crc_members":len(d),"manifest_entries":len(hashes),"native_arch":"aarch64","native_candidate":d["revision.txt"].decode().strip(),"plain_domain":len(normal),"observed_domain":len(normal),"exact_dynamic_calls":2*len(normal),"changed_machine_calls_rejected_despite_identical_returns":len(broken),"admission_refusals":4,"original_elf_sha256":h(d["checked.elf"]),"negative_elf_sha256":h(d["missing-call.elf"]),"native_rows_sha256":h(d["actual.csv"])}
if __name__=="__main__":print(json.dumps(verify(Path(sys.argv[1])),indent=2,sort_keys=True))
