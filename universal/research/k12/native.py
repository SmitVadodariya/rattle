"""No mocked Linux writes. Check both native output and official interpretation against kernel sinks."""
import fcntl,json,os,subprocess,sys
from pathlib import Path
out,cage,exe,compiler,*mirs=sys.argv[1:]
out=Path(out)
base=['bash',cage]
results={}
for name,mode in [('native',base+[exe]),('interpreter',base+[compiler,'interpret','--crate-name','iofixture','--output','{result}',*mirs,'build/stage3/iofixture.mir'])]:
    cases={}
    for case,device,expect in [('regular',None,0),('badfd','/dev/null',0),('nospc','/dev/full',28),('short-then-eagain',None,11)]:
        buffered=None; stream=None
        if case=='short-then-eagain':
            r,w=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
            assert fcntl.fcntl(w,fcntl.F_SETPIPE_SZ,4096)==4096
            stream=w
        elif device: stream=os.open(device,os.O_RDONLY if case=='badfd' else os.O_WRONLY)
        else: buffered=subprocess.PIPE
        try:
            result=f'build/stage3/io-{os.getpid()}-{case}.result'
            p=subprocess.run([result if a=='{result}' else a for a in mode],stdout=stream if stream is not None else buffered,stderr=subprocess.PIPE,timeout=48)
            payload=p.stdout
        finally:
            if stream is not None: os.close(stream)
            if case=='short-then-eagain':
                with os.fdopen(r,'rb') as rd: payload=rd.read()
        (out/f'{name}-{case}.stderr').write_bytes(p.stderr)
        if payload is not None: (out/f'{name}-{case}.stdout').write_bytes(payload)
        # interpret normally logs guest I/O then prints it from its own CLI. A
        # host flush failure is intentionally not treated as a guest errno.
        host_failure=name=='interpreter' and case in {'nospc','short-then-eagain'}
        if host_failure:
            assert p.returncode==1 and p.stderr.startswith(b"error: can't print the program's output:"),(name,case,p.returncode,p.stderr)
            assert (f'(os error {expect})'.encode() in p.stderr),(case,p.stderr)
        else:
            assert p.returncode==0,(name,case,p.returncode,p.stderr)
            assert p.stderr==f'seam_errno={expect}\n'.encode(),(name,case,p.stderr)
        if case=='regular': assert payload==b'R'*8192,(name,len(payload))
        if case=='short-then-eagain': assert payload==b'R'*4096,(name,len(payload))
        if name=='interpreter' and not host_failure: assert Path(result).read_text().strip()=='returned 0'
        cases[case]={'errno':expect,'failure_layer':'interpreter-cli-export' if host_failure else 'guest-code','accepted_bytes_measurable': len(payload) if payload is not None else None}
    results[name]=cases
for k in ('regular','badfd'): assert results['native'][k]==results['interpreter'][k]
for k in ('nospc','short-then-eagain'):
    assert results['native'][k]['errno']==results['interpreter'][k]['errno']
    assert results['native'][k]['accepted_bytes_measurable']==results['interpreter'][k]['accepted_bytes_measurable']
(out/'linux-sinks.json').write_text(json.dumps(results,indent=2,sort_keys=True)+'\n')
print(json.dumps(results,sort_keys=True))
