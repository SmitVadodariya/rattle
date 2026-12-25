"""K38 independent archive readback and local replay of two exact generated Wasm commands."""
from pathlib import Path,PurePosixPath
import hashlib,io,json,stat,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parent
PINS={
 "aarch64.zip":(10936,"67711bc564f91618ad640e56e94f1fe60c6d65556902968e92cff93814b315e0","aarch64"),
 "x86_64.zip":(10934,"79c95ccbe01e02f5b70df56bea19f7ddd4526cf657ed3d83b15a5f16aaea287f","x86_64")}
DUAL="fbd37a9601e90621a5211705139e6b0a6b540bfad29d08d030005d6c99c16425"
OBSERVER="48810cbd596d143787d668bc14bd0aeb909e2ea7091e46cba7a42a324ca68e4b"
RECORD="c2b12933651ff272ec8b7b0a9f5348df64c19f1fba325f036b2113f4ad1a700c"
SOURCE="4656d2768f6c5ca38033e2bca36ba49f1b4cc44fefb1661833bb27b6d8214dbb"
MIR="1f61c580aea0ef950e5a54f957decb36c9c5d97922d5bb5f4d97b02495d254be"
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path,pin):
    b=Path(path).read_bytes();n,h,arch=PINS[pin];need((len(b),sha(b))==(n,h),pin+" digest")
    z=zipfile.ZipFile(io.BytesIO(b));names=z.namelist()
    need(z.testzip() is None and len(set(names))==len(names),pin+" CRC/duplicate")
    for row in z.infolist():
        p=PurePosixPath(row.filename);need(not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(row.external_attr>>16),"unsafe member")
    members={}
    for line in z.read("input.sha256").decode().splitlines():
        h,name=line.split("  ",1);need(name not in members and sha(z.read(name))==h,"archive input manifest "+name);members[name]=h
    need(set(members)|{"input.sha256"}==set(names),"unmanifested member")
    host=z.read("host.txt").decode().splitlines();need(len(host)==3 and host[0].endswith(" "+arch) and host[1]=="1.0.34","host/toolchain")
    for name,h in (("dual.wasm",DUAL),("observer.wasm",OBSERVER),("observations.json",RECORD),("variants.rt",SOURCE),("variants.mir",MIR)):
        need(sha(z.read(name))==h,pin+" "+name)
    p=json.loads(z.read("source-proof.json"));need(p["points"]==12 and p["moments"]==72 and p["no_overlap"] is True and p["rejected_receipt_mutations"]==5,"source proof")
    need(len(json.loads(z.read("controls.json")))==3,"negative admission controls")
    o=json.loads(z.read("observations.json"))
    v=list(range(256,-1,-1))
    need(o=={"plain":[[x,2] for x in v],"observer":[[x,2,2] for x in v]},"actual domain observation")
    return z,host,len(members)
def main(paths,runner):
    a,ha,na=load(paths[0],"aarch64.zip");x,hx,nx=load(paths[1],"x86_64.zip")
    compare=("dual.wat","dual.wasm","observer.wat","observer.wasm","observations.json","variants.rt","variants.mir","lent.jsonl","change.jsonl","dual-loans.jsonl","source-proof.json","controls.json","provenance.json")
    for name in compare:need(a.read(name)==x.read(name),"cross-host "+name)
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)
        for name in ("dual.wasm","observer.wasm"):(p/name).write_bytes(a.read(name))
        subprocess.run(["node",str(runner),folder],check=True,timeout=20)
        need((p/"observations.json").read_bytes()==a.read("observations.json"),"local replay differs")
    print(json.dumps({"hosts":[ha,hx],"manifest_verified":[na,nx],"zip_members":[len(a.namelist()),len(x.namelist())],
       "cross_host_exact_files":len(compare),"observations_per_host":514,"runtime_observer_calls_per_input":2,
       "plain_wasm_bytes":len(a.read("dual.wasm")),"observer_wasm_bytes":len(a.read("observer.wasm")),
       "local_wasm_replay":True,"full_compiler_proof":False},indent=2))
if __name__=="__main__":
    main(sys.argv[1:3] or [R/p for p in PINS],Path(sys.argv[3]) if len(sys.argv)>3 else R.parent/"run.cjs")
