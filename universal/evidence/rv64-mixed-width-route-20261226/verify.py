"""Read-only verification of cross/board ZIP and actual compiler receipts."""
import hashlib,io,json,re,struct,sys,zipfile
from pathlib import Path,PurePosixPath
KS=('addok','addfail','subok','subfail','tag2','tag255')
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
    t=unpack(c['original-producer.zip'],'eb4be1f933bfb91ce29f82f4fd3675a34c57288d205de89c65cb34d74475a758')
    need(c['manifest']==p['manifest'] and c['provenance']==p['provenance'],'transport')
    need(c['provenance']==b'candidate=77d223941d264f709cfa29bacd392609103d067e\nproducer=1684902c102b097047fa6baa1234130e82bb77fe\n','provenance')
    m={};lines=c['manifest'].decode().splitlines()
    for l in lines:
        need(bool(re.fullmatch(r'[0-9a-f]{64}  \./.+',l)),'bad manifest line');m[l[68:]]=l[:64]
    need(len(m)==len(lines) and set(m)==set(c)-{'manifest'} and all(sha(c[k])==v for k,v in m.items()),'manifest completeness')
    board=p['board.txt'].decode();need('Linux riscv64' in board and 'thead,th1520' in board.lower() and 'qemu' not in board.lower(),'physical board')
    h,n=json.loads(c['host-results.json']),json.loads(p['rv64-results.json'])
    need(set(h)==set(n)==set(KS),'inventory')
    outcomes={}
    for k in KS:
        for suff in ('.rt','.mir','-native.elf','-native.stdout','-native.stderr','-native.status','-interpreter-result.txt','-checked_add.jsonl','-checked_sub.jsonl','-route.jsonl','-main.jsonl'):
            need(c[k+suff]==t[k+suff],'producer content drift')
        source=t[k+'.rt'].decode();g=re.search(r'if route\((\w+), (\w+), (\w+)\) == (\w+) \{ (\d+) \} else \{ (\d+) \}',source)
        a,b,tag,compare,yes,no=(int(x,0) for x in g.groups());need(0<=a<2**64 and 0<=b<2**32 and 0<=tag<256,'widths')
        need(h[k]['source_arguments']==n[k]['source_arguments']==[a,b,tag],'source arguments')
        q=row('S',0,0,0)+row('R',a,b,tag)
        failure=None
        if tag==0:
            q+=row('A',a,b,0);v=a+b
            if v>=2**64:failure=('add','checked_add',3,'[2, 1]')
        elif tag==1:
            q+=row('B',a,b,0);v=a-b
            if v<0:failure=('subtract','checked_sub',6,'[2, 2, 1]')
        else:v=b
        x=t[k+'-native.stderr'];i=t[k+'-interpreter-result.txt'];r=-4 if failure else yes if v==compare else no
        name=failure[0] if failure else None
        need(n[k]['checked_failure']==h[k]['checked_failure']==name,'arithmetic branch')
        if failure:
            reason,sym,line,path=failure
            need(t[k+'-native.status']==b'132\n' and i.startswith(b'aborted: UserAbort\n') and ('route_fixture::'+sym).encode() in i and f'route_fixture::route at {path}: a call'.encode() in i,'original call path')
            need(x==f'panicked at build/capsule/route-{k}.rt:{line}:5:\nattempt to {reason} with overflow\n'.encode(),'original panic bytes')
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
        outcomes[k]={'primary_return':r,'checked_failure':name,'route_tag':tag,'physical_sha256':images,'original_x64_elf_sha256':sha(t[k+'-native.elf']),'original_packed_mir_sha256':sha(t[k+'.mir'])}
    return dict(cross_zip_sha256=cd,physical_zip_sha256=pd,producer_zip_sha256=sha(c['original-producer.zip']),cross_members=len(c),physical_members=len(p),manifest_entries=len(m),original_producer_members=len(t),hardware=board.splitlines(),actual_primary_native_images=6,actual_observer_images=6,distinct_root_programs=6,outcomes=outcomes)
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:]),indent=2))
