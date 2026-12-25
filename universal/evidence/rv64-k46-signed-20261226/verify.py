"""Read-only exact artifact and signed source/fault boundary audit."""
import hashlib,io,json,re,struct,sys,zipfile
from pathlib import Path,PurePosixPath
CASES=('exact','swapped','wrong_high','narrow_neg','narrow_pos','overflow_neg','overflow_pos')
VALID={'exact':42,'swapped':4,'wrong_high':5}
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
    # Independently enumerate signed source loops. On the four actual source
    # fault roots derive the offending intermediate directly from source operands.
    if k not in VALID:
        match=re.search(r'signedlib::mix\((-?\d+)i8, (-?\d+)i16\)',src.decode())
        need(match is not None,'fault source literals')
        a,b=map(int,match.groups())
        if a==0:
            need(not -128<=b<=127,'source cast in range')
            category,code,site,op,v='LossyCast',1,'3.1','cast_i16_to_i8',b
        else:
            v=b*(2 if a<b else 3);need(not -32768<=v<=32767,'source arithmetic in range')
            category,code,site,op='Overflow',2,'5.2','mul_strict_i16'
        text=f'typed-fault {category} signedlib::mix@{site} {op}\n'.encode()+row('F',code,v,0)
        return -4,category,site,v,text,row('S',0,0,0)+row('I',a,b,0)+text,dict(helper_entries=1,helper_returns=0,loop_headers=0,structured_exits=0)
    events=[('S',0,0,0)]
    def observe(a,b):
        need(-128<=a<=127 and -32768<=b<=32767 and (a!=0 or -128<=b<=127),'signed ABI source domain')
        if a<b:
            x,y=3*a,2*b;r=x-y
        else:
            x,y=5*a,3*b;r=x+y
        need(all(-32768<=v<=32767 for v in (x,y,r)),'original valid case intermediate width')
        events.extend((('I',a,b,0),('H',a,b,r)))
    if k=='swapped':
        events.extend((('T',1,0,0),('T',3,0,0)));observe(-8,-128);status=4
    else:
        for a in range(-128,128):
            events.append(('T',1,0,0))
            for b in range(-8,9):
                events.append(('T',3,0,0));observe(a,b)
            events.extend((('T',3,0,0),('X',2,1,0)));observe(a,-128);observe(a,127)
        events.extend((('T',1,0,0),('X',0,1,0)));observe(1,1000)
        status=5 if k=='wrong_high' else 42
        if status==42:observe(-1,-1000)
    events.append(('R',status,0,0))
    tr=b''.join(row(*e) for e in events)
    counts={n:sum(e[0]==c for e in events) for n,c in (('helper_entries','I'),('helper_returns','H'),('loop_headers','T'),('structured_exits','X'))}
    return status,None,None,None,b'',tr,counts
def audit(c,p,cd,pd):
    c=unzip(Path(c).read_bytes(),cd);p=unzip(Path(p).read_bytes(),pd)
    t=unzip(c['original-k46.zip'],'5922dd4d213d7d6b0d7d1f967145d78a9542dbb5848b7b276153517fa7298179')
    need(c['manifest']==p['manifest'] and c['provenance']==p['provenance'],'transport')
    need(c['provenance']==b'candidate=f53732b20f04a5599326118e3c29827d7e1cdf34\noriginal=716c7f5d571f9f81dc78665bd2dbccbce24d10f9\n','candidate or source identity')
    m={}
    for l in c['manifest'].decode().splitlines():
        need(bool(re.fullmatch(r'[0-9a-f]{64}  \./.+',l)),'manifest line');need(l[68:] not in m,'duplicate manifest path');m[l[68:]]=l[:64]
    need(set(m)==set(c)-{'manifest'} and all(sha(c[k])==v for k,v in m.items()),'manifest completeness')
    tm={l[66:]:l[:64] for l in t['SHA256SUMS'].decode().splitlines()}
    need(len(tm)==173 and set(tm)==set(t)-{'SHA256SUMS','terminal.tsv'} and all(sha(t[k])==v for k,v in tm.items()) and t['terminal.tsv']==b'complete\t0\n','original manifest')
    board=p['board.txt'].decode();need('Linux riscv64' in board and 'thead,th1520' in board.lower() and 'qemu' not in board.lower(),'physical hardware')
    h,n=json.loads(c['host-results.json']),json.loads(p['rv64-results.json']);g=json.loads(t['gate.json'])
    need(g['source_witness_verified'] is True and g['native_fault_equivalence']=='FAIL','native discrepancy erased')
    need(set(h)==set(n)==set(CASES),'original root inventory')
    counts_file=dict(l.split() for l in c["machine-call-sites.txt"].decode().splitlines());need(len(counts_file)==14,"native machine-site record inventory")
    outcomes={}
    for k in ('helper',*CASES):
        gate=g['helper'] if k=='helper' else g['cases'][k]
        for field,suff in [('source','.rt'),('typed','.jsonl'),('mir','.mir')]:
            need(t[k+suff]==c[k+suff] and sha(t[k+suff])==gate[field],'original typed/source drift')
        if k=='helper':continue
        ret,kind,site,v,stderr,trace,counts=oracle(k,t[k+'.rt'])
        need(t[k+'.native.elf']==c[k+'.native.elf'] and sha(t[k+'.native.elf'])==gate['native'],'original native image')
        native=ret if k in VALID else 43
        official=f'returned {ret}' if k in VALID else f'faulted: {kind}'
        need(t[k+'.native.status']==f'{native}\n'.encode() and t[k+'.interp-process.status']==b'0\n' and all(t[k+s]==b'' for s in ('.native.err','.native.out','.interp.err','.interp.out')),'original native witness output')
        if kind:
            coords=', '.join(site.split('.'));need(t[k+'.interp.status'].startswith((official+'\n').encode()) and f'in signedlib::mix at [{coords}]: an assignment'.encode() in t[k+'.interp.status'] and gate['native_fault_equivalence']=='FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED','original checked failure boundary')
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
                    count=c[f+'.main'].decode().count('<original_mix>')
                    need(count==int(counts_file[f[:-4]]) and count in ({5,6} if k in VALID else {1}),'actual machine call geometry')
        outcomes[k]=dict(target_return=ret,original_native_x64_exit=native,official_interpreter=official,interpreter_fault_site=site,offending_signed_value=v,**counts,physical_elf_hashes=hashes,actual_machine_call_sites={f:int(counts_file[f[:-4]]) for f in hashes},original_typed_call_sites=gate["call_sites"],observer_trace_sha256=sha(trace),observer_trace_bytes=len(trace),source_sha256=gate['source'],typed_sha256=gate['typed'],packed_mir_sha256=gate['mir'])
    return dict(cross_zip_sha256=cd,physical_zip_sha256=pd,original_k46_sha256=sha(c['original-k46.zip']),cross_members=len(c),physical_members=len(p),manifest_entries=len(m),original_members=len(t),original_manifest_entries=len(tm),hardware=board.splitlines(),actual_primary_native_images=7,actual_observer_images=7,original_native_fault_equivalence='FAIL (x64 returned 43; official interpreter faulted)',cases=outcomes)
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:]),indent=2))
