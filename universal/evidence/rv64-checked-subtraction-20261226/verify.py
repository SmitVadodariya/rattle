"""Read-only independent verification of the original Github Actions ZIP files. Never executes binaries."""
import hashlib,io,json,re,sys,zipfile
from pathlib import Path,PurePosixPath
from collections import Counter
def sha(b):return hashlib.sha256(b).hexdigest()
def check(v,msg):
    if not v:raise ValueError(msg)
def unzip(b,digest):
    check(sha(b)==digest,'wrong zip sha256')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names=z.namelist();check(len(names)==len(set(names)) and not z.testzip() and sum(e.file_size for e in z.infolist())<12<<20,'bad CRC/ZIP size/duplicate')
        check(all(not p.startswith('/') and '..' not in PurePosixPath(p).parts and '\\' not in p and z.getinfo(p).file_size<6<<20 for p in names),'bad member')
        return {p:z.read(p) for p in names}
def run(cp,pp,cd,pd):
    c=unzip(Path(cp).read_bytes(),cd);p=unzip(Path(pp).read_bytes(),pd)
    t=unzip(c['typed.zip'],'e4e753d8dd04bda01d889d4ba121963ce84dd4fb6b1e53bd74c5219b2acc255a')
    check(c['provenance']==p['provenance']==b'candidate=27908ef72fd624b8b44ca1f185425ad1ac090fa4\nproducer=43b6901b21150fdb189d5d5a8eaf9ff571a99179\n','provenance')
    check(c['manifest']==p['manifest'],'transport')
    files=c['manifest'].decode().splitlines();m={r[68:]:r[:64] for r in files if re.fullmatch(r'[0-9a-f]{64}  \./.+',r)}
    check(len(m)==len(files) and set(m)==set(c)-{'manifest'} and all(sha(c[x])==v for x,v in m.items()),'incomplete manifest')
    board=p['board.txt'].decode();check('Linux riscv64' in board and ('TH1520' in board.upper() or 'T-Head' in board) and 'qemu' not in board.lower(),'hardware identity')
    h=json.loads(c['sub-host.json']);n=json.loads(p['sub-rv64.json']);targets={}
    check(t['ok-native.status']==b'67\n' and t['under-native.status']==b'132\n' and t['ok-interpreter-result.txt']==b'returned 67\n' and t['under-interpreter-result.txt'].startswith(b'aborted: UserAbort\n'),'original controls')
    for k in ('ok','under'):
        for suffix in ('.rt','.mir','-native.elf','-native.stdout','-native.stderr','-native.status','-interpreter-result.txt','-subtract.jsonl','-main.jsonl'):check(t[k+suffix]==c[k+suffix],'source/typed evidence tampered')
        rows=n[k]['cases'];eh=n[k]['sha256'];hh=h[k]['sha256'];target=c[k+'-rv64.elf'];host=c[k+'-host.elf']
        check(n[k]['machine']==243 and int.from_bytes(target[18:20],'little')==243 and sha(target)==eh and h[k]['machine']==62 and int.from_bytes(host[18:20],'little')==62 and sha(host)==hh,'ELF identity')
        check(rows==h[k]['cases'] and len(rows)==147 and len({tuple(r['argv']) for r in rows})==147,'test parity/count')
        err=t['under-native.stderr'].replace(b'subtract-under.rt',('subtract-'+k+'.rt').encode());counts=Counter()
        check(b':3:5:\nattempt to subtract with overflow\n' in err,'source report')
        for r in rows:
            a,b=(int(z,16) for z in r['argv']);check(0<=a<2**64 and 0<=b<2**64,'parameters')
            exp=(0,f'{a-b:016x}\n'.encode(),b'') if a>=b else (-4,b'',err)
            check((r['rc'],bytes.fromhex(r['stdout']),bytes.fromhex(r['stderr']))==exp,'result');counts[r['rc']]+=1
        check(dict(counts)=={0:74,-4:73},'counts')
        targets[k]=dict(executions=len(rows),normal=counts[0],native_sigill=counts[-4],image_sha256=eh,image_bytes=len(target),original_x64_elf_sha256=sha(t[k+'-native.elf']),packed_mir_sha256=sha(t[k+'.mir']))
    return dict(producer_archive_sha256=sha(c['typed.zip']),cross_archive_sha256=cd,physical_archive_sha256=pd,cross_members=len(c),board_members=len(p),verified_manifest_files=len(m),original_producer_members=len(t),board=board.splitlines(),physical_executions=294,distinct_argument_pairs=147,targets=targets)
if __name__=='__main__':print(json.dumps(run(*sys.argv[1:]),indent=2))
