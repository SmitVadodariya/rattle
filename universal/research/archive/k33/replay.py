"""Replay the immutable K33 typed operation inventory and compare to the original K31 MIRs."""
import base64,hashlib,io,json,pathlib,zipfile
root=pathlib.Path(__file__).resolve().parent
def read(name,digest):
 b=base64.b64decode((root/name).read_bytes())
 if hashlib.sha256(b).hexdigest()!=digest: raise ValueError(name)
 z=zipfile.ZipFile(io.BytesIO(b))
 if z.testzip() is not None: raise ValueError('ZIP integrity')
 return z
def verify(z,source):
 def must(x,why):
  if not x: raise ValueError(why)
 def pkt(k,s): return [json.loads(line) for line in z.read(k+'-'+s+'.jsonl').splitlines()]
 result=json.loads(z.read('summary.json'))
 for n,h in result['inputs'].items(): must(hashlib.sha256(source.read(n+'.mir')).hexdigest()==h,n)
 a=pkt('variants','lent'); b=pkt('variants','change')
 must([x.get('op') for x in a if 'op' in x]==['storage','store','assign','direct_call','assign','return','end_storage'],'caller op order')
 must([x.get('op') for x in b if 'op' in x]==['assign','store','return'],'callee op order')
 must([x['complete'] for x in a+b if 'complete' in x]==[6,3],'original statement counts')
 must(all(x[0]['target_authorized'] is False for x in (a,b)),'scope')
 must(a==pkt('mismatch-callee','lent') and b==pkt('mismatch-caller','change'),'control changed both functions')
 calls=lambda p:[x for x in p if x.get('op')=='direct_call']
 must(len(calls(a))==1 and len(calls(pkt('mismatch-caller','lent')))==2,'call control')
 c=calls(a)[0]; must(c['dst']==4 and c['callee']==b[0]['item'] and c['args']==[{'copy':3}],'callee binding')
 payload=lambda f:next(x['value']['args'][0]['const']['bits'] for x in f if x.get('op')=='assign' and x['value']['op']=='construct' and x['value']['variant']==1)
 must((payload(b),payload(pkt('mismatch-callee','change')))==(1,2),'payload control')
 print('PASS: all 3 original compiler MIR digests; 6 source packets; the unchanged caller/callee and both real source changes are distinguished.')
if __name__=='__main__':
 verify(read('packed-inventory.zip.b64','ce0d5810c04d5fa05a5e8132fb9854d2507402d25463f176639559c171729ef3'),read('../k31/moment-receipt.zip.b64','c78f6a31a163bea292e6c1d7c3c4a5da861ee7d054457096e525af4519558999'))
