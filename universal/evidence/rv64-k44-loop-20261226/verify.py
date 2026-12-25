"""Independent archive and full loop/call trace verifier. No archived binary execution."""
import hashlib,io,json,re,struct,sys,zipfile
from pathlib import Path,PurePosixPath
CASES=('exact','swapped','wrong_high')
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unzip(data,digest):
    need(sha(data)==digest,'artifact seal')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        ns=z.namelist();need(len(ns)==len(set(ns)) and not z.testzip() and sum(i.file_size for i in z.infolist())<12<<20,'bad ZIP')
        need(all(not n.startswith('/') and '..' not in PurePosixPath(n).parts and '\\' not in n and z.getinfo(n).file_size<4<<20 for n in ns),'unsafe ZIP member')
        return {n:z.read(n) for n in ns}
def image(raw,machine):
    need(raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==machine,'machine')
    phoff=struct.unpack_from('<Q',raw,32)[0];ents,count=struct.unpack_from('<HH',raw,54)
    need(all(struct.unpack_from('<I',raw,phoff+j*ents)[0]!=3 for j in range(count)),'dynamic program interpreter')
def oracle(k):
    # Independent direct enumeration, not execution of lowerer or validator.
    def mix(a,b):
        weights=(3,5) if a<b else (7,11);return a*weights[0]+b*weights[1]
    events=[('S',0,0,0)]
    if k=='swapped':
        events += [('T',1,0,0),('T',3,0,0),('H',0,0,0),('T',3,0,0),('H',1,0,7)]
        code=4
    else:
        for a in range(256):
            events.append(('T',1,0,0))
            events.extend(e for b in range(17) for e in (('T',3,0,0),('H',a,b,mix(a,b))))
            events += [('T',3,0,0),('X',2,1,0),('H',a,513,mix(a,513))]
        events += [('T',1,0,0),('X',0,1,0),('H',2,513,2571)]
        code=5 if k=='wrong_high' else 33
        if code==33:events.append(('H',255,3,1818))
    events.append(('R',code,0,0))
    return code,b''.join((f'{n} {a:016x} {b:016x} {c:016x}\n').encode() for n,a,b,c in events),dict(helper_calls=sum(r[0]=='H' for r in events),loop_headers=sum(r[0]=='T' for r in events),structured_exits=sum(r[0]=='X' for r in events))
def audit(c,p,cd,pd):
    c=unzip(Path(c).read_bytes(),cd);p=unzip(Path(p).read_bytes(),pd)
    t=unzip(c['original-k44.zip'],'516a2e5f5837041d76648ebe677fff86efc0e5a6d0b347cf97a0782a23c4c889')
    need(c['manifest']==p['manifest'] and c['provenance']==p['provenance'],'transport')
    need(c['provenance']==b'candidate=9337ba50a3f80b3b222eb49e4370ac21acf1170f\noriginal=b66f59988ef831813464254e9b13dfd581836caa\n','candidate or source identity')
    m={};lines=c['manifest'].decode().splitlines()
    for l in lines:
        need(bool(re.fullmatch(r'[0-9a-f]{64}  \./.+',l)),'bad manifest line');m[l[68:]]=l[:64]
    need(len(m)==len(lines) and set(m)==set(c)-{'manifest'} and all(sha(c[k])==v for k,v in m.items()),'manifest completeness')
    tm={l[66:]:l[:64] for l in t['SHA256SUMS'].decode().splitlines()}
    need(len(tm)==94 and set(tm)==set(t)-{'SHA256SUMS','terminal.tsv'} and all(sha(t[k])==v for k,v in tm.items()) and t['terminal.tsv']==b'complete\t0\n','original manifest')
    board=p['board.txt'].decode();need('Linux riscv64' in board and 'thead,th1520' in board.lower() and 'qemu' not in board.lower(),'real hardware')
    h,n=json.loads(c['host-results.json']),json.loads(p['rv64-results.json']);g=json.loads(t['gate.json'])
    need(set(h)==set(n)==set(CASES),'original root inventory')
    outcomes={}
    for k in ('helper',*CASES):
        gate=g['helper'] if k=='helper' else g['cases'][k]
        for field,suff in [('source','.rt'),('typed','.jsonl'),('mir','.mir')]:
            need(t[k+suff]==c[k+suff] and sha(t[k+suff])==gate[field],'original typed/source drift')
        if k=='helper':continue
        code,tr,counts=oracle(k)
        need(t[k+'.native.elf']==c[k+'.native.elf'] and sha(t[k+'.native.elf'])==gate['native'],'original native image')
        need(t[k+'.native.status']==f'{code}\n'.encode() and t[k+'.interp.status']==f'returned {code}\n'.encode() and all(t[k+s]==b'' for s in ('.native.err','.native.out','.interp.out','.interp.err')),'original source outputs')
        need(h[k]['counters']==n[k]['counters']==counts and len(h[k]['results'])==len(n[k]['results'])==2,'trace counters')
        hashes={}
        for ix,obs in enumerate((False,True)):
            for q,tag,arch,z in ((h,'host',62,c),(n,'rv64',243,p)):
                r=q[k]['results'][ix];f=k+'-'+tag+('-observe' if obs else '')+'.elf';raw=c[f];image(raw,arch)
                expected=tr if obs else b'';tf=k+'-'+tag+('-observe' if obs else '')+'.stderr'
                need(r['machine']==arch and r['sha256']==sha(raw) and r['size']==len(raw),'image seal')
                need((r['argv'],r['observed'],r['rc'],r['stdout'],r['stderr_file'],r['stderr_sha256'],r['stderr_length'])==([],obs,code,'',tf,sha(expected),len(expected)) and z[tf]==expected,'trace/output bytes')
                if tag=='rv64':hashes[f]=sha(raw)
        outcomes[k]=dict(return_status=code,**counts,physical_elf_hashes=hashes,trace_sha256=sha(tr),trace_bytes=len(tr),source_sha256=gate['source'],typed_sha256=gate['typed'],packed_mir_sha256=gate['mir'])
    return dict(cross_zip_sha256=cd,physical_zip_sha256=pd,original_k44_sha256=sha(c['original-k44.zip']),cross_members=len(c),physical_members=len(p),manifest_entries=len(m),original_members=len(t),original_manifest_entries=len(tm),hardware=board.splitlines(),actual_primary_native_images=3,actual_observer_images=3,cases=outcomes)
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:]),indent=2))
