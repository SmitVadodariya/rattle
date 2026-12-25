"""Read-only exact artifact and signed source/fault boundary audit."""
import hashlib,io,json,re,struct,sys,zipfile
from pathlib import Path,PurePosixPath
CASES=('exact','wrong_first','wrong_tail','overflow_max','overflow_inner')
VALID={'exact':61,'wrong_first':4,'wrong_tail':8}
FAULT_NATIVE={'overflow_max':41,'overflow_inner':43}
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
    # Independent direct rank enumeration and triangular expression, not executing the target lowering.
    events=[('S',0,0,0)];max_frames=0;fault_depth=0
    def invoke(n,bias):
        nonlocal max_frames,fault_depth
        need(0<=n<=255 and 0<=bias<=65535,'recursion domain')
        max_frames=max(max_frames,n+1)
        events.extend(('I',rank,bias,n-rank+1) for rank in range(n,-1,-1))
        for rank in range(n+1):
            result=bias+rank*(rank+1)//2
            if result>65535:
                fault_depth=n-rank+1
                return result,rank,bias
            events.append(('H' if rank==n else 'h',rank,bias,result))
        return None
    def metric():
        counts={k:sum(e[0]==v for e in events) for k,v in [('entries','I'),('completed_self_edges','h'),('completed_root_edges','H'),('loop_headers','T'),('structured_exits','X')]}
        counts.update(completed_edges=counts['completed_self_edges']+counts['completed_root_edges'],max_frames=max_frames,fault_depth=fault_depth);return counts
    def trace():return b''.join(row(*e) for e in events)
    if k in FAULT_NATIVE:
        m=re.search(r'recfold::sum\((\d+)u8, (\d+)u16\)',src.decode());need(m is not None,'actual fault source literals')
        n,bias=map(int,m.groups());fault=invoke(n,bias);need(fault is not None,'fault did not occur')
        value,rank,b=fault;need(value==65536,'actual failed recursive sum value')
        diag=b'typed-fault Overflow recfold::sum@2.4 add_strict_u16\n'+row('F',2,value,0)+row('D',fault_depth,rank,b)
        return -4,'Overflow','recfold::sum@2.4',value,diag,trace()+diag,metric()
    def ok(n,bias):need(invoke(n,bias) is None,'valid source unexpectedly faulted')
    if k=='wrong_first':
        events.append(('T',1,0,0));ok(0,1);status=4
    else:
        for n in range(64):
            events.append(('T',1,0,0));tri=n*(n+1)//2
            for bias in (0,7,65535-tri):ok(n,bias)
        events.extend((('T',1,0,0),('X',0,1,0)));ok(255,32895);ok(13,19)
        status=8 if k=='wrong_tail' else 61
    events.append(('R',status,0,0));return status,None,None,None,b'',trace(),metric()
def audit(c,p,cd,pd):
    c=unzip(Path(c).read_bytes(),cd);p=unzip(Path(p).read_bytes(),pd)
    t=unzip(c['original-k50.zip'],'7d4b2154b8933a50c607b5be162cf546f2e97753178c9262b1bfc843102a6fca')
    need(c['manifest']==p['manifest'] and c['provenance']==p['provenance'],'transport')
    need(c['provenance']==b'candidate=e74d157d1fd8c207a3d6c295feeebe9a03bfe0d8\noriginal=90cbeca1a334482e697981acd9355ad595e77cf0\n','candidate or source identity')
    m={}
    for l in c['manifest'].decode().splitlines():
        need(bool(re.fullmatch(r'[0-9a-f]{64}  \./.+',l)),'manifest line');need(l[68:] not in m,'duplicate manifest path');m[l[68:]]=l[:64]
    need(set(m)==set(c)-{'manifest'} and all(sha(c[k])==v for k,v in m.items()),'manifest completeness')
    tm={l[66:]:l[:64] for l in t['SHA256SUMS'].decode().splitlines()}
    need(len(tm)==135 and set(tm)==set(t)-{'SHA256SUMS','terminal.tsv'} and all(sha(t[k])==v for k,v in tm.items()) and t['terminal.tsv']==b'complete\t0\n','original manifest')
    board=p['board.txt'].decode();need('Linux riscv64' in board and 'thead,th1520' in board.lower() and 'qemu' not in board.lower(),'physical hardware')
    h,n=json.loads(c['host-results.json']),json.loads(p['rv64-results.json']);g=json.loads(t['gate.json'])
    need(g['source_witness_verified'] is True and g['native_fault_equivalence']=='FAIL_OR_UNPROVEN','native discrepancy erased')
    need(set(h)==set(n)==set(CASES),'original root inventory')
    counts_file={l.split()[0]:tuple(map(int,l.split()[1:])) for l in c['machine-call-sites.txt'].decode().splitlines()};need(len(counts_file)==10,'machine site inventories')
    outcomes={}
    need(g['recurrence_observed']==dict(item='10120499857636372731',rank_parameter=0,rank_local=4,decrement_definition_row=20,recursive_call_row=21,bias_parameter_unchanged=True),'source decreasing-rank receipt')
    for k in ('helper',*CASES):
        gate=g[k] if k=='helper' else g['cases'][k]
        for field,suff in [('source','.rt'),('typed','.jsonl'),('mir','.mir')]:
            need(t[k+suff]==c[k+suff] and sha(t[k+suff])==gate[field],'original typed/source drift')
        if k=='helper':continue
        ret,kind,site,v,stderr,trace,counts=oracle(k,t[k+'.rt'])
        need(t[k+'.native.elf']==c[k+'.native.elf'] and sha(t[k+'.native.elf'])==gate['native'],'original native image')
        native=ret if k in VALID else FAULT_NATIVE[k]
        official=f'returned {ret}' if k in VALID else f'faulted: {kind}'
        need(t[k+'.native.status']==f'{native}\n'.encode() and t[k+'.interp-process.status']==b'0\n' and all(t[k+s]==b'' for s in ('.native.err','.native.out','.interp.err','.interp.out')),'original native witness output')
        if kind:
            fun,loc=site.split('@');coords=', '.join(loc.split('.'));need(t[k+'.interp.status'].startswith((official+'\n').encode()) and f'in {fun} at [{coords}]: an assignment'.encode() in t[k+'.interp.status'] and gate['native_fault_equivalence']=='FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED','original checked failure boundary')
            need(t[k+'.interp.status'].count(b'in recfold::sum')==counts['fault_depth'],'original recursive stack depth mismatch')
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
                    root=c[f+'.main'].decode();self_dis=c[f+'.helper'].decode();count=(root.count('<original_sum>'),len(re.findall(r'jal(?:r)?\s+[^\n]*<original_sum>',self_dis)))
                    need(count==counts_file[f[:-4]] and count[0] in (range(5,9) if k in VALID else (1,)) and count[1]==1,'actual native self-call graph')
        outcomes[k]=dict(target_return=ret,original_native_x64_exit=native,official_interpreter=official,interpreter_fault_site=site,offending_signed_value=v,**counts,physical_elf_hashes=hashes,actual_machine_call_sites={f:counts_file[f[:-4]] for f in hashes},original_typed_call_sites=gate["call_sites"],observer_trace_sha256=sha(trace),observer_trace_bytes=len(trace),source_sha256=gate['source'],typed_sha256=gate['typed'],packed_mir_sha256=gate['mir'])
    return dict(cross_zip_sha256=cd,physical_zip_sha256=pd,original_k50_sha256=sha(c['original-k50.zip']),cross_members=len(c),physical_members=len(p),manifest_entries=len(m),original_members=len(t),original_manifest_entries=len(tm),hardware=board.splitlines(),actual_primary_native_images=5,actual_observer_images=5,original_native_fault_equivalence='FAIL (x64 returned 41/43; official interpreter faulted)',cases=outcomes)
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:]),indent=2))
