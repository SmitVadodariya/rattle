"""Bind compiler captures to complete unchanged and source-mutated paths."""
import json
from pathlib import Path
import re
import sys
from lower import translate, schema, Unsupported

root,out=map(Path,sys.argv[1:])
orig=(root/'original-main.txt').read_text()
mut=(root/'mutant-main.txt').read_text()
assert orig==mut,'unchanged app must have byte-identical typed MIR'
producer=(root/'original-record.txt').read_text()
changed=(root/'mutant-record.txt').read_text()
old='Constant(Int(U8), 4)]))'
assert producer.count(old)==1 and producer.replace(old,old.replace('4','5'))==changed
src=(root/'records.rt').read_text();alt=(root/'records-mutant.rt').read_text()
assert src.count('after: 4,')==1 and src.replace('after: 4,','after: 5,')==alt
layout=(root/'original-layout.txt').read_text()
assert layout==(root/'mutant-layout.txt').read_text()
for k,expected in (('original',0),('mutant',1)):
 assert (root/f'native-{k}.status').read_text().strip()==str(expected)
 assert (root/f'interpreter-{k}-result.txt').read_text().strip()==f'returned {expected}'
 for channel in ('stdout','stderr'):
  for platform in ('native','interpreter'):
   assert not (root/f'{platform}-{k}.{channel}').read_bytes()
translate(root,out)
receipts={}
controls={
 'bad-field':orig.replace('[Field(0, 3)]','[Field(0, 5)]',1),
 'unadmitted-place':orig.replace('[Field(0, 3)]','[Unaligned]',1),
 'unbound-branch':orig.replace('Exit(1)','Exit(999)',1),
 'substituted-call':orig.replace('9050541498867708228','9050541498867708229'),
}
for k,s in controls.items():
 assert s!=orig
 try: translate(root,None,app_override=s)
 except Unsupported as e: receipts[k]=str(e)
 else: raise AssertionError('unsupported MIR accepted: '+k)
for k,s,d in [
 ('missing-repr-C',src.replace('#[repr(C)]',''),layout),
 ('invented-layout',src,layout.replace('align: 1','align: 8')),
 ('mismatched-layout',src,layout.replace('Int(U8), Int(U8)','Int(U16), Int(U8)',1)),
]:
 try: schema(s,d)
 except Unsupported as e: receipts[k]=str(e)
 else: raise AssertionError('bad layout accepted: '+k)
assert len(receipts)==7
dynamic={
 'oob':orig.replace('Element(Copy(20))','Element(Constant(Usize, 5))'),
 'wrong-view':orig.replace('Const(5), Array(1, 2)','Const(6), Array(1, 2)'),
 'uninitialized':orig.replace('2:Store(Place { pointer: Copy(1), ty: Term(0), projections: [] }, Copy(5))\n','').replace('total_statements=54','total_statements=53'),
}
for k,s in dynamic.items():
 assert s!=orig
 testdir=out/k;testdir.mkdir()
 translate(root,testdir,app_override=s)
 (out/(k+'.c')).write_bytes((testdir/'original.c').read_bytes())
(out/'admission.json').write_text(json.dumps(receipts,indent=2)+'\n')
print(json.dumps(receipts))
