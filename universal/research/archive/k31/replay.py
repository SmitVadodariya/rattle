"""Run with: python3 replay.py moment-receipt.zip.b64"""
import base64, hashlib, io, json, pathlib, sys, zipfile
def need(b,why):
    if not b: raise ValueError(why)
def replay(raw):
    need(hashlib.sha256(raw).hexdigest()=='c78f6a31a163bea292e6c1d7c3c4a5da861ee7d054457096e525af4519558999','archive digest')
    z=zipfile.ZipFile(io.BytesIO(raw))
    need(z.testzip() is None,'ZIP integrity')
    rows=[json.loads(l) for l in z.read('original.jsonl').splitlines()]
    def one(k):
        a=[r for r in rows if r['kind']==k]
        need(len(a)==1,k); return a[0]
    d=one('moment-domain'); a=one('same-admission')
    need((d['points'],d['variables'],d['call_point'],d['main_end'],d['cancel_start'])==(9,5,5,9,9),'domain')
    need((a['loan_point'],a['point'],a['loan'],a['root'],a['same_compiler_body'],a['official_solution'])==(4,5,0,1,True,True),'not the original admitted loan')
    m=[r for r in rows if r['kind']=='loan-moment']
    def moments(seq):
        need(len(seq)==27 and {(r['p'],r['phase']) for r in seq}=={(i,j) for i in range(9) for j in range(3)},'one record per point and phase')
        expected={(4,2),(5,0),(5,1)}
        for r in seq:
            need(type(r['live_holders']) is int and r['live_holders']==int((r['p'],r['phase']) in expected),'live holder transition')
            need(r['hidden'] is False and r['given'] is False,'possible hidden or returned holder')
            need(r['call_origin_live'] is False and r['call_origin_has_atom'] is True,'call-origin evidence')
        need({(r['p'],r['statement']) for r in seq if r['statement'] in ('call','return')}=={(5,'call'),(8,'return')},'paths')
    moments(m)
    for pt,ph,key,value in [(6,0,'live_holders',1),(4,2,'live_holders',0),(5,0,'given',True),(7,1,'hidden',True),(5,2,'call_origin_live',True)]:
        mutated=[dict(r) for r in m]
        next(r for r in mutated if (r['p'],r['phase'])==(pt,ph))[key]=value
        try: moments(mutated)
        except ValueError: pass
        else: raise ValueError('false record accepted')
    for k in ('native','interpreter'):
        need(z.read(k+'.status').decode().strip()==('27' if k=='native' else 'returned 27') and not z.read(k+'.stdout'),k+' golden')
    print('PASS: 9 original source points, all 27 loan moments, 5 readback mutation controls, native/interpreter status 27.')
if __name__=='__main__':
    replay(base64.b64decode(pathlib.Path(sys.argv[1]).read_bytes()))
