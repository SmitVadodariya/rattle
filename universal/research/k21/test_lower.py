import json
from pathlib import Path
import sys
from lower import Lower, Unsupported

root,out=map(Path,sys.argv[1:])
original=(root/'original-main.txt').read_text()
mutant=(root/'mutant-main.txt').read_text()
old='Store(Place { pointer: Copy(5), ty: Int(U8), projections: [] }, Constant(Int(U8), 7))'
new=old.replace('), 7))','), 221))')
assert original.count(old)==1 and original.replace(old,new)==mutant,'unexpected actual compiled source difference'
assert (root/'native-original.status').read_text().strip()=='7'
assert (root/'native-mutant.status').read_text().strip()=='221'
assert (root/'interpreter-original-result.txt').read_text().strip()=='returned 7'
assert (root/'interpreter-mutant-result.txt').read_text().strip()=='returned 221'
for suffix in ['native-original','native-mutant','interpreter-original','interpreter-mutant']:
 for ext in ['.stdout','.stderr']:
  assert (root/(suffix+ext)).read_bytes()==b''
want={'WithStorage':1,'Store':2,'AddressOf':1,'Addr':1,'WithAddr':1,'Load':1}
for n,src in (('original',original),('mutant',mutant)):
 l=Lower(src);c=l.body()
 assert l.counts==want and l.std==[] and l.entry=="Start"
 (out/(n+'-main.c')).write_text(c)
# Corrupt authenticated source shapes to exercise the reducer's own constraints
# without claiming these intentionally malformed traces came from upstream.
memory='Store(Place { pointer: Copy(1), ty: Int(U8), projections: [] }, Constant(Int(U8), 0))'
second_root=original.splitlines()
second_root[0]=second_root[0].replace('Int(U32), Unit, RawPointer','Int(U32), NonNull, RawPointer')
assert second_root[2].startswith('0:WithStorage(') and second_root[-3]=='0:EndStorage'
second_root[3:-3]=['1:WithStorage(13,Int(U8))']+['2:'+s[2:] for s in second_root[3:-3]]+['1:EndStorage']
second_root[-1]='total_statements=13'
wrong_root='\n'.join(second_root).replace('WithAddr, [Copy(6), Copy(3)]','WithAddr, [Copy(13), Copy(3)]')+'\n'
tests={
 'forged-integer-address': (original.replace('WithAddr, [Copy(6), Copy(3)]','WithAddr, [Copy(6), Constant(Usize, 1024)]'), 'with_addr requires'),
 'same-width-foreign-root': (wrong_root,'with_addr requires'),
 'invented-offset': (original.replace('pointer: Copy(8), ty: Int(U8), projections: []','pointer: Copy(8), ty: Int(U8), projections: [Further(Constant(Usize, 1))]'), 'unsupported projection'),
 'ended-lifetime': (original.replace('1:Assign(0, Load(Place { pointer: Copy(8), ty: Int(U8), projections: [] }))\n0:EndStorage','0:EndStorage\n0:Assign(0, Load(Place { pointer: Copy(8), ty: Int(U8), projections: [] }))'), 'storage lifetime ended'),
 'uninitialized-load': (original.replace('1:'+memory+'\n','').replace('1:'+old+'\n','').replace('total_statements=12','total_statements=10'), 'load before initialization'),
 'wrong-width': (original.replace('pointer: Copy(8), ty: Int(U8), projections','pointer: Copy(8), ty: Int(U32), projections'), 'not the original live scalar storage extent'),
}
receipt={}
for name,(src,expected) in tests.items():
 assert src!=original
 try:
  Lower(src).body()
 except Unsupported as e:
  assert expected in str(e), (name,str(e))
  receipt[name]=str(e)
 else:
  raise AssertionError("unsafe case accepted: "+name)
(out/'admission.json').write_text(json.dumps({'operations':want,'rejections':receipt},indent=2)+'\n')
print(json.dumps({'operations':want,'rejections':receipt}))
