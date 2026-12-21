from pathlib import Path
import sys
import json
from lower import make, Unsupported
root,out=map(Path,sys.argv[1:])
m=(root/'main.txt').read_text()
d=(root/'layout.txt').read_text()
r=(root/'reset.txt').read_text()
assert (root/'native.status').read_text().strip()=='0'
assert (root/'interpreter-result.txt').read_text().strip()=='returned 0'
for k in ('native','interpreter'):
 for t in ('stdout','stderr'):
  assert not (root/f'{k}.{t}').read_bytes()
res=make(root,out)
assert res['alignment']==64 and res['size']==64 and res['field_offset']==0
for k,v in {'WithStorage':2,'ResetCall':2,'Addr':2,'AlignmentRemainder':2,'AddressEquality':1,
            'RealEnter':1,'RealLeave':1,'Construct':2,'Load':4}.items():
 assert res['counts'][k]==v
controls=[
 ('weaker-alignment',d.replace('align: 64','align: 32'),None,None),
 ('non-power-of-two-alignment',d.replace('align: 64','align: 48'),None,None),
 ('foreign-field',None,None,r.replace('Field(0, 0)','Field(0, 1)')),
 ('wrong-address-test',None,m.replace('Constant(Usize, 64)','Constant(Usize, 32)',1),None),
 ('observable-sticky-static',None,m.replace('Intrinsic(Addr, [Copy(10)])','Intrinsic(Addr, [Copy(0)])',1),None),
 ('wrong-target-call',None,m.replace('11894360107162502924','11894360107162502925',2),None),
]
denied={}
for k,d1,m1,r1 in controls:
 assert d1!=d and m1!=m and r1!=r
 try:make(root,None,decl=d1,body=m1,reset_mut=r1)
 except Unsupported as e:denied[k]=str(e)
 else:raise AssertionError('untrusted change admitted: '+k)
(out/'lowering.json').write_text(json.dumps({'positive':res,'rejected':denied},indent=2)+'\n')
print(json.dumps({'positive':res,'rejected':denied}))
