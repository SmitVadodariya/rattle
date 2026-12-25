"""Read-only verification of cross/board ZIP and actual compiler receipts."""
import hashlib,io,json,re,struct,sys,zipfile
from pathlib import Path,PurePosixPath
KS=('normal','edge','first','second')
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unpack(data,digest):
    need(sha(data)==digest,'artifact seal')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        ns=z.namelist()
        need(len(ns)==len(set(ns)) and not z.testzip() and sum(x.file_size for x in z.infolist())<16<<20,'bad ZIP CRC/size')
        need(all(not n.startswith('/') and '..' not in PurePosixPath(n).parts and '\\' not in n and z.getinfo(n).file_size<2<<20 for n in ns),'unsafe ZIP member')
        return {n:z.read(n) for n in ns}
def image(raw,machine):
    need(raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==machine,'machine')
    phoff=struct.unpack_from('<Q',raw,32)[0];ents,count=struct.unpack_from('<HH',raw,54)
    need(all(struct.unpack_from('<I',raw,phoff+j*ents)[0]!=3 for j in range(count)),'dynamic program interpreter')
def row(k,*args):return (k+' '+' '.join(f'{a:016x}' for a in args)+'\n').encode()
def audit(c,p,cd,pd):
    c=unpack(Path(c).read_bytes(),cd);p=unpack(Path(p).read_bytes(),pd)
    t=unpack(c['original-producer.zip'],'51704ff39138aea6e3b5b511044e7c2363641facb8afc36ce7b75eac297d8135')
    need(c['manifest']==p['manifest'] and c['provenance']==p['provenance'],'transport')
    need(c['provenance']==b'candidate=b58afbd18a956d26660097b9c5e79b8564af0fd9\nproducer=1f1f4c704a6f0c4cf4294ad2a766021d30772f49\n','provenance')
    m={};lines=c['manifest'].decode().splitlines()
    for l in lines:
        need(bool(re.fullmatch(r'[0-9a-f]{64}  \./.+',l)),'bad manifest line');m[l[68:]]=l[:64]
    need(len(m)==len(lines) and set(m)==set(c)-{'manifest'} and all(sha(c[k])==v for k,v in m.items()),'manifest completeness')
    board=p['board.txt'].decode();need('Linux riscv64' in board and 'thead,th1520' in board.lower() and 'qemu' not in board.lower(),'physical board')
    h,n=json.loads(c['host-results.json']),json.loads(p['rv64-results.json'])
    need(set(h)==set(n)==set(KS),'inventory')
    outcomes={}
    for k in KS:
        for suff in ('.rt','.mir','-native.elf','-native.stdout','-native.stderr','-native.status','-interpreter-result.txt','-difference.jsonl','-compose.jsonl','-main.jsonl'):
            need(c[k+suff]==t[k+suff],'producer content drift')
        source=t[k+'.rt'].decode();g=re.search(r'if compose\((\w+), (\w+), (\w+)\) == (\d+) \{ (\d+) \} else \{ (\d+) \}',source)
        a,b,v,w,yes,no=(int(x,0) for x in g.groups());need(h[k]['source_arguments']==n[k]['source_arguments']==[a,b,v],'runtime arguments')
        q=row('S',0,0,0)+row('C',a,b,v)+row('D',a,b,0)
        edge=1 if a<b else 0
        if not edge:q+=row('D',a-b,v,0);edge=2 if a-b<v else 0
        x=t[k+'-native.stderr'];i=t[k+'-interpreter-result.txt'];r=-4 if edge else yes if a-b-v==w else no
        need(n[k]['first_failing_call']==h[k]['first_failing_call']==edge,'call edge')
        if edge:
            need(t[k+'-native.status']==b'132\n' and i.startswith(b'aborted: UserAbort\n') and f'composition::compose at [{edge}]: a call'.encode() in i,'original panic call sequence')
            need(x==f'panicked at build/capsule/compose-{k}.rt:3:5:\nattempt to subtract with overflow\n'.encode(),'original panic bytes')
        else:
            need(t[k+'-native.status']==f'{r}\n'.encode() and i==f'returned {r}\n'.encode() and not x,'original return')
            q+=row('L',r,0,0)
        need(t[k+'-native.stdout']==b'','original stdout')
        need(len(h[k]['results'])==len(n[k]['results'])==2,'result cardinality')
        images={}
        for index,obs in enumerate((False,True)):
            for platform,res,arch in (('host',h[k]['results'][index],62),('rv64',n[k]['results'][index],243)):
                f=k+'-'+platform+('-observe' if obs else '')+'.elf'
                raw=c[f];image(raw,arch)
                need(res['machine']==arch and res['sha256']==sha(raw) and len(raw)==res['size'],'binary identity')
                need((res['argv'],res['observed'],res['rc'],bytes.fromhex(res['stdout']),bytes.fromhex(res['stderr']))==([],obs,r,b'',q+x if obs else x),'execution result')
                if platform=='rv64':images[f]=res['sha256']
        outcomes[k]={'primary_return':r,'failing_nested_call':edge,'physical_sha256':images,'original_x64_elf_sha256':sha(t[k+'-native.elf']),'original_packed_mir_sha256':sha(t[k+'.mir'])}
    return dict(cross_zip_sha256=cd,physical_zip_sha256=pd,producer_zip_sha256=sha(c['original-producer.zip']),cross_members=len(c),physical_members=len(p),manifest_entries=len(m),original_producer_members=len(t),hardware=board.splitlines(),actual_primary_native_images=4,actual_observer_images=4,distinct_root_programs=4,outcomes=outcomes)
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:]),indent=2))
