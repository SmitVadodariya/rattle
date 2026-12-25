"""Read-only exact artifact and signed source/fault boundary audit."""
import hashlib,io,json,re,struct,sys,zipfile
from pathlib import Path,PurePosixPath
CASES=('exact','wrong_route','wrong_tail','cast_fault','leaf_overflow','bridge_overflow')
VALID={'exact':51,'wrong_route':4,'wrong_tail':5}
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unzip(data,digest):
    need(sha(data)==digest,'artifact seal')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        ns=z.namelist();need(len(ns)==len(set(ns)) and not z.testzip() and sum(i.file_size for i in z.infolist())<20<<20,'bad ZIP')
        need(all(not n.startswith('/') and '..' not in PurePosixPath(n).parts and '\\' not in n and z.getinfo(n).file_size<5<<20 for n in ns),'unsafe ZIP member')
        return {n:z.read(n) for n in ns}
def image(raw,machine):
    need(raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==machine,'machine')
    phoff=struct.unpack_from('<Q',raw,32)[0];ents,count=struct.unpack_from('<HH',raw,54)
    need(all(struct.unpack_from('<I',raw,phoff+j*ents)[0]!=3 for j in range(count)),'dynamic interpreter')
def row(k,a,b,c):return (k+' '+' '.join(f'{x%2**64:016x}' for x in (a,b,c))+'\n').encode()
def oracle(k,src):
    # Independent direct enumeration of the pinned source formula and actual nested graph.
    events=[('S',0,0,0)]
    def leaf(a,b):
        need(0<=a<=255 and 0<=b<=65535,'unsigned leaf argument domain')
        events.append(('l',a,b,0))
        x,y=(3*a,5*b) if a<b else (7*a,11*b)
        if max(x,y)>65535:return None,('Overflow',2,'mixlib::mix@3.2' if x<=65535 and a<b else 'unexpected','mul_strict_u16',max(x,y))
        v=x+y;need(v<=65535,'unexpected leaf sum boundary')
        events.append(('L',a,b,v));return v,None
    def bridge(a,b):
        need(-128<=a<=127 and 0<=b<=65535,'bridge signed/unsigned ABI')
        events.append(('b',a,b,0));part,err=leaf(abs(a),b)
        if err:return err
        if part>32767:return ('LossyCast',1,'route::adjust@5','cast_u16_to_i16',part)
        r=2*a-part if a<0 else part+3*a
        if not -32768<=r<=32767:return ('Overflow',2,'route::adjust@7.2','add_strict_i16',r)
        events.append(('B',a,b,r));return None
    def metric():
        cc={k:sum(e[0]==v for e in events) for k,v in [('leaf_entries','l'),('leaf_returns','L'),('bridge_entries','b'),('bridge_returns','B'),('loop_headers','T'),('structured_exits','X')]}
        cc['complete_edges']=cc['leaf_returns']+cc['bridge_returns'];return cc
    def btrace():return b''.join(row(*e) for e in events)
    def success(a,b):need(bridge(a,b) is None,'source valid arithmetic unexpectedly faulted')
    if k not in VALID:
        m=re.search(r'route::adjust\((-?\d+)i8, (\d+)u16\)',src.decode());need(m is not None,'fault source literals')
        a,b=map(int,m.groups());err=bridge(a,b);need(err is not None,'source invalid case did not fault')
        kind,reason,site,op,value=err
        expected={'cast_fault':('LossyCast','route::adjust@5',35003),'leaf_overflow':('Overflow','mixlib::mix@3.2',70000),'bridge_overflow':('Overflow','route::adjust@7.2',33147)}[k]
        need((kind,site,value)==expected,'independent fault boundary mismatch')
        diag=f'typed-fault {kind} {site} {op}\n'.encode()+row('F',reason,value,0)
        return -4,kind,site,value,diag,btrace()+diag,metric()
    if k=='wrong_route':
        events.extend((('T',1,0,0),('T',3,0,0)));success(0,0);status=4
    else:
        for a in range(-128,128):
            events.append(('T',1,0,0))
            for b in range(17):
                events.append(('T',3,0,0));success(a,b)
            events.extend((('T',3,0,0),('X',2,1,0)));success(a,513)
        events.extend((('T',1,0,0),('X',0,1,0)));success(-2,513)
        status=5 if k=='wrong_tail' else 51
        if status==51:v,err=leaf(2,513);need(v==2571 and err is None,'original tail')
    events.append(('R',status,0,0));return status,None,None,None,b'',btrace(),metric()
def audit(c,p,cd,pd):
    c=unzip(Path(c).read_bytes(),cd);p=unzip(Path(p).read_bytes(),pd)
    t=unzip(c['original-k48.zip'],'4be63b7ad68b80e471ed0f98c7841281967f9b98e0b586e77db86eafa30e10c2')
    need(c['manifest']==p['manifest'] and c['provenance']==p['provenance'],'transport')
    need(c['provenance']==b'candidate=1a75520fb511fa62c9cfe8f7ce49fdc9fac51bff\noriginal=68fa88c0b71e39d93aa980f5efc65d42b77f56e1\n','candidate or source identity')
    m={}
    for l in c['manifest'].decode().splitlines():
        need(bool(re.fullmatch(r'[0-9a-f]{64}  \./.+',l)),'manifest line');need(l[68:] not in m,'duplicate manifest path');m[l[68:]]=l[:64]
    need(set(m)==set(c)-{'manifest'} and all(sha(c[k])==v for k,v in m.items()),'manifest completeness')
    tm={l[66:]:l[:64] for l in t['SHA256SUMS'].decode().splitlines()}
    need(len(tm)==167 and set(tm)==set(t)-{'SHA256SUMS','terminal.tsv'} and all(sha(t[k])==v for k,v in tm.items()) and t['terminal.tsv']==b'complete\t0\n','original manifest')
    board=p['board.txt'].decode();need('Linux riscv64' in board and 'thead,th1520' in board.lower() and 'qemu' not in board.lower(),'physical hardware')
    h,n=json.loads(c['host-results.json']),json.loads(p['rv64-results.json']);g=json.loads(t['gate.json'])
    need(g['source_witness_verified'] is True and g['native_fault_equivalence']=='FAIL_OR_UNPROVEN','native discrepancy erased')
    need(set(h)==set(n)==set(CASES),'original root inventory')
    counts_file={l.split()[0]:tuple(map(int,l.split()[1:])) for l in c['machine-call-sites.txt'].decode().splitlines()};need(len(counts_file)==12,'machine site inventories')
    outcomes={}
    need(g['graph']=={'12657741053890004266':[], '1944560504946820345':['12657741053890004266'], '5209923313332352725':['12657741053890004266','1944560504946820345']},'source graph')
    for k in ('leaf','bridge',*CASES):
        gate=g[k] if k in ('leaf','bridge') else g['cases'][k]
        for field,suff in [('source','.rt'),('typed','.jsonl'),('mir','.mir')]:
            need(t[k+suff]==c[k+suff] and sha(t[k+suff])==gate[field],'original typed/source drift')
        if k in ('leaf','bridge'):continue
        ret,kind,site,v,stderr,trace,counts=oracle(k,t[k+'.rt'])
        need(t[k+'.native.elf']==c[k+'.native.elf'] and sha(t[k+'.native.elf'])==gate['native'],'original native image')
        native=ret if k in VALID else 43
        official=f'returned {ret}' if k in VALID else f'faulted: {kind}'
        need(t[k+'.native.status']==f'{native}\n'.encode() and t[k+'.interp-process.status']==b'0\n' and all(t[k+s]==b'' for s in ('.native.err','.native.out','.interp.err','.interp.out')),'original native witness output')
        if kind:
            fun,loc=site.split('@');coords=', '.join(loc.split('.'));need(t[k+'.interp.status'].startswith((official+'\n').encode()) and f'in {fun} at [{coords}]: an assignment'.encode() in t[k+'.interp.status'] and gate['native_fault_equivalence']=='FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED','original checked failure boundary')
            if k=='leaf_overflow':need(b'in route::adjust at [4]: a call' in t[k+'.interp.status'],'original nested frame missing')
        else:need(t[k+'.interp.status']==(official+'\n').encode() and gate['native_fault_equivalence']=='not_applicable','original native/interpreter return')
        need(h[k]['counters']==n[k]['counters']==counts and len(h[k]['results'])==len(n[k]['results'])==2,'trace counters')
        hashes={}
        for ix,obs in enumerate((False,True)):
            for result,tag,arch,z in ((h,'host',62,c),(n,'rv64',243,p)):
                rec=result[k];need(rec['official_interpreter']==official and rec['original_native_x64_exit']==native,'original native mismatch metadata')
                r=rec['results'][ix];f=k+'-'+tag+('-observe' if obs else '')+'.elf';raw=c[f];image(raw,arch)
                expected=trace if obs else stderr;tf=k+'-'+tag+('-observe' if obs else '')+'.stderr'
                need(r['machine']==arch and r['sha256']==sha(raw) and r['size']==len(raw),'physical image seal')
                need((r['argv'],r['observed'],r['rc'],r['stdout'],r['stderr_file'],r['stderr_sha256'],r['stderr_length'])==([],obs,ret,'',tf,sha(expected),len(expected)) and z[tf]==expected,'physical checked signed output bytes')
                if tag=='rv64':
                    hashes[f]=sha(raw)
                    root=c[f+'.main'].decode();count=(root.count('<original_adjust>'),root.count('<original_mix>'),c[f+'.bridge'].decode().count('<original_mix>'))
                    need(count==counts_file[f[:-4]] and count[:2] in ({(3,1),(4,1)} if k in VALID else {(1,0)}) and count[2] in (1,2) and '<original_adjust>' not in c[f+'.helper'].decode(),'actual machine call graph')
        outcomes[k]=dict(target_return=ret,original_native_x64_exit=native,official_interpreter=official,interpreter_fault_site=site,offending_signed_value=v,**counts,physical_elf_hashes=hashes,actual_machine_call_sites={f:counts_file[f[:-4]] for f in hashes},original_typed_call_sites=gate["call_sites"],observer_trace_sha256=sha(trace),observer_trace_bytes=len(trace),source_sha256=gate['source'],typed_sha256=gate['typed'],packed_mir_sha256=gate['mir'])
    return dict(cross_zip_sha256=cd,physical_zip_sha256=pd,original_k48_sha256=sha(c['original-k48.zip']),cross_members=len(c),physical_members=len(p),manifest_entries=len(m),original_members=len(t),original_manifest_entries=len(tm),hardware=board.splitlines(),actual_primary_native_images=6,actual_observer_images=6,original_native_fault_equivalence='FAIL (x64 returned 43; official interpreter faulted)',cases=outcomes)
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:]),indent=2))
