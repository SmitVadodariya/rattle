"""Independently verify returned bytes, execution observations, machine identity, controls."""
import hashlib,json,re,struct,sys
from pathlib import Path
def need(x,why):
    if not x:raise ValueError(why)
def native(out):
    geometry="pointer=8/8 option=2/1 tag=0 payload=1 trace=32 addrs=8 before=24\n"
    need((out/"geometry.txt").read_text()==geometry,"native geometry")
    need((out/"native-oracle.tsv").read_text()=="exact\t27\treturned 27\nwrong\t2\treturned 2\n","reference full-domain driver")
    expected=[(i,int(i!=0),i-1 if i else 0,1,1,1,1,2,1,(1|((i-1)<<8)) if i else 0,257) for i in range(256,-1,-1)]
    (out/"expected.csv").write_text("".join(",".join(map(str,r))+"\n" for r in expected))
    def rows(name):
        return [tuple(map(int,s.split(","))) for s in (out/name).read_text().splitlines()]
    need(rows("actual.csv")==expected,"original native execution differs from independent expected rows")
    need(not (out/"native.stderr").read_bytes(),"unexpected native stderr")
    need((out/"native.status").read_text().strip()=="0","nonzero native status")
    mut=rows("missing-call.csv")
    need(len(mut)==257 and all(r[:7]==e[:7] and r[7:9]==(1,0) and r[9]==e[9] and r[10]==0 for r,e in zip(mut,expected,strict=True)),"dropped-call sensitivity: observer did not distinguish wrong binary despite returns matching")
    for n in ("checked","missing-call"):
        b=(out/(n+".elf")).read_bytes()
        need(b[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",b,18)[0]==183,"not an AArch64 ELF")
        dis=(out/(n+".objdump")).read_text()
        for fn,leaf,count in [("plain_target","plain_target_change",2),("observed_target","observed_target_change",2 if n=="checked" else 1)]:
            region=dis.split("<"+fn+">:\n",1)[1].split("\n\n",1)[0]
            need(len(re.findall(r"\bbl\s+[0-9a-f]+\s+<"+leaf+r">",region))==count,"native target must call actual leaf: "+n+":"+fn)
    need(len(json.loads((out/"admission-rejections.json").read_text()))==4,"admission negatives")
    print(json.dumps({"native_inputs":257,"plain_matches":257,"observer_matches":257,"dynamic_calls":514,"same_private_cell_inputs":257,"missing_call_negative_detected":257,"admission_rejections":4,"data_sha256":hashlib.sha256((out/"actual.csv").read_bytes()).hexdigest()},sort_keys=True))
if __name__=="__main__":native(Path(sys.argv[1]))
