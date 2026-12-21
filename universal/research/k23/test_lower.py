import json
from pathlib import Path
import sys
from lower import compile_program, Layout, Unsupported

r,out=map(Path,sys.argv[1:])
orig=(r/'original-main.txt').read_text()
mut=(r/'mutant-main.txt').read_text()
call='Constant(Int(U64), 18446744073709551615), Constant(Int(U64), 2)])'
assert orig.count(call)==1
assert orig.replace(call,call.replace(', 2)])',', 1)])'))==mut
for k in ['add','distance','sign','layout']:
 assert (r/f'original-{k}.txt').read_bytes()==(r/f'mutant-{k}.txt').read_bytes()
assert (r/'wide.rt').read_bytes().replace(b'total: add(0xffff_ffff_ffff_ffff, 2),',b'total: add(0xffff_ffff_ffff_ffff, 1),')==(r/'wide-mutant.rt').read_bytes()
for v,n in [('original',7),('mutant',0)]:
 assert (r/f'native-{v}.status').read_text().strip()==str(n)
 assert (r/f'interpreter-{v}-result.txt').read_text().strip()==f'returned {n}'
 for process in ['native','interpreter']:
  for pipe in ['stdout','stderr']:
   assert (r/f'{process}-{v}.{pipe}').read_bytes()==b''
 evidence=compile_program(r,out,v)
 assert evidence['layout']=={'size':32,'align':16,'order':[1,0],'offset':{1:0,0:16},'field_types':['Int(U8)','Int(U128)']}
 assert evidence['main_ops']=={'Call':3,'Construct':1,'Extract':3,'Gt':1,'Shr(Strict)':1,'Eq':2}
 (out/f'{v}-inventory.json').write_text(json.dumps(evidence,indent=2)+'\n')
controls={
 'bad-field':orig.replace('Extract(Copy(1), 0, 1)','Extract(Copy(1), 0, 2)',1),
 'uninitialized-field':orig.replace('Constant(Int(U8), 7), Copy(2)','Constant(Int(U8), 7)',1),
 'unadmitted-raw-view':orig.replace('Extract(Copy(1), 0, 1)','Load(Place { pointer: Copy(1), ty: Term(0), projections: [] })',1),
 'would-truncate-constant':orig.replace('WideConstant(Int(U128), 18446744073709551616)','Constant(Int(U64), 18446744073709551616)',1),
 'overshift':orig.replace('Constant(Int(I32), 64)','Constant(Int(I32), 128)',1),
 'wrong-callee':orig.replace('12476254568363153647','12476254568363153648'),
}
denied={}
for k,c in controls.items():
 assert c!=orig
 try: compile_program(r,None,'original',replace_main=c)
 except Unsupported as e: denied[k]=str(e)
 else: raise AssertionError('unadmitted body accepted: '+k)
layout=(r/'original-layout.txt').read_text()
for k,d in {
 'duplicate-layout-field':layout.replace('orders: [[1, 0]]','orders: [[1, 1]]'),
 'invented-explicit-alignment':layout.replace('align: 1, valid: None','align: 8, valid: None'),
 'guessed-layout-without-order':layout.replace('orders: [[1, 0]]','orders: []'),
}.items():
 assert d!=layout
 try: Layout(d)
 except Unsupported as e: denied[k]=str(e)
 else: raise AssertionError('unsupported layout accepted: '+k)
assert len(denied)==9
(out/'admission.json').write_text(json.dumps(denied,indent=2)+'\n')
print(json.dumps(denied))
