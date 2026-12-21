"""Extend the K9 test module with source-lowered concrete Drop dispatch. Never a generic destructor."""
import importlib.util,pathlib,sys,json,hashlib,base64,re
ROOT=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('k9',ROOT.parent/'k9/lower.py');k9=importlib.util.module_from_spec(spec);spec.loader.exec_module(k9)
b,sec,con,get,set_,leb,lp,need,sha=k9.b,k9.sec,k9.con,k9.get,k9.set_,k9.leb,k9.lp,k9.need,k9.sha
D,C,W,A,P,S,U='8449337010140951690','17078354789434516078','17924270456139803606','8293809470383543647','7281988228242725011','4249293567927217184','15874053545103134875'
I,F='13964988360723914664','12401001413336440019'
ORDER=[U,S,P,A,C,W,D,F,I]
IDX={v:i+2 for i,v in enumerate(ORDER)}
# The non-escaping source range and slice are scalar-replaced into pairs, not given an invented memory layout.
PARAM={F:1,I:1,U:0,S:0,P:0,A:1,C:4,W:1,D:1}
LOCALS={F:1,I:4,U:0,S:0,P:1,A:6,C:4,W:5,D:15}
HASH={"8449337010140951690":"183f8d11f25751763c6aae64bf90296ddbb4cb73defe26419a6712d042d8cb0c","17078354789434516078":"da7ba9097ab345e077f778476dd0480c5ca0b348e75b0fc96af2d798feeda564","17924270456139803606":"f9e56680be27718ff0aa71f5d3012e25ae551c7e9bbae0653727a2a7d59131ee","8293809470383543647":"6bf177195503b3a84b2da0c8a42dc82991733a3ebe46a9eb90ff8c3dab30faa8","7281988228242725011":"7ae8ab3c66a329cf733ebe02b6efb8565d09cbe7d381f24daca478991882cc2d","4249293567927217184":"7d953e929d4ab6c26694643d1ffc0c97e285c838952519a2ac9f0f83d787fd7e","15874053545103134875":"df1fb07dfe99adf0cb8a03f3606c7ffa7b2f1cb36199d7dbb730ad57656d6c4d"}
HASH.update({"13964988360723914664":"31c56f2105b3606a0f115f96c76a939c7621f01f1c0c17893b22d3442831da9e","12401001413336440019":"ed39de32e79f5a6be5ede4cb23d895d4eb5ac64e02c2d3ef46a69dc791e5551e"})
def checked(w):
 need(w['u32_drops_nothing']==U and w['slot_drops_nothing']==S and w['concrete_drops_nothing']==[True,True] and w['rejected_mutations']==4,'bad K7 resolved impl pair')
 need(w['client_iterator_witness'][1]=='1587781380744789540' and w['client_u32_witness'][1]=='3713296701635248778' and w['array_glue_args'][2][1]=='18245947947399123029','wrong caller or actual array witness')
def extfn(i,body,g,wrong=False):
 need(sha(body.encode())==HASH[i],'unknown/mutated core '+i)
 # A separate scratch-free ABI only for these exact monomorphizations. For clear(a_slice,s,e)
 # two logical fields of the slice take the first two parameters. All its source vars after
 # parameter 0 therefore shift by one Wasm local.
 ix=lambda n: int(n)+(1 if i==C and int(n)>0 else 0)
 def G(n):return get(ix(n))
 def S_(n):return set_(ix(n))
 pairs={}
 def operand(s):
  if m:=re.fullmatch(r'Copy\((\d+)\)',s):return G(m[1])
  if m:=re.fullmatch(r'Constant\((?:Unit|Bool|Usize), (\d+)\)',s):return con(0 if wrong and i==U else m[1])
  raise ValueError('operand '+s)
 def addr(s):
  m=re.fullmatch(r'Place \{ pointer: Copy\((\d+)\), ty: Term\(\d+\), projections: \[(.*)\] \}',s);need(m,'unknown place')
  offs={'':0,'Field(0, 0), Field(0, 0)':g['wasm_window_offset']+g['wasm_start_offset'],'Field(0, 0), Field(0, 1)':g['wasm_window_offset']+g['wasm_end_offset'],'Field(0, 0), Field(0, 2)':g['wasm_window_offset']+g['wasm_items_offset'],'Field(0, 2)':g['wasm_items_offset'],'Field(0, 0)':g['wasm_window_offset']}
  need(m[2] in offs,'unsupported projection');return G(m[1])+con(offs[m[2]])+b(0x6a)
 cs=[]
 for line in body.splitlines()[2:]:
  if line.startswith(('DIRECT:','IMPL:','METHOD:','total_statements=')):continue
  depth,s=line.split(':',1)
  if m:=re.fullmatch(r'Assign\((\d+), (.+)\)',s):
   n,x=m[1],m[2]
   if i==F and x=='Intrinsic(Transmute(Term(4), Term(3)), [Copy(0)])':
    # Exact by-value [u32;7] -> [Slot<u32>;7] transmute. Tested words are all initialized.
    need(g['wasm_slot_size']==4 and g['wasm_slots_size']==28 and g['wasm_slot_inner']==0 and g['wasm_slots_alignment']==4,'slot/array ABI mismatch')
    v=con(320)+G(0)+con(28)+b(0xfc,0x0a,0,0)+con(320);cs.append(v+S_(n));continue
   if i==I and x=='Construct(Term(4), 0, [Constant(Usize, 0), Copy(3), Copy(4)])':
    v=con(384+g['wasm_start_offset'])+con(0)+b(0x36,2,0)+con(384+g['wasm_end_offset'])+G(3)+b(0x36,2,0)
    v+=con(384+g['wasm_items_offset'])+G(4)+con(g['wasm_slots_size'])+b(0xfc,0x0a,0,0)+con(384);cs.append(v+S_(n));continue
   if i==I and x=='Construct(Term(2), 0, [Copy(2)])':
    need(g['wasm_window_offset']==0,'unsupported wrapper packing')
    v=con(64)+G(2)+con(g['wasm_iterator_size'])+b(0xfc,0x0a,0,0)+con(64);cs.append(v+S_(n));continue
   if m:=re.fullmatch(r'Construct\(Term\((5|8)\), 0, \[Copy\((\d+)\), Copy\((\d+)\)\]\)',x):
    need(i==D,'unscoped scalar pair');pairs[n]=(m[2],m[3]);continue
   if m:=re.fullmatch(r'Extract\(Copy\((\d+)\), 0, ([01])\)',x):v=G(pairs[m[1]][int(m[2])])
   elif m:=re.fullmatch(r'(Load|AddressOf)\((Place .+)\)',x):v=addr(m[2])+(b(0x28,2,0) if m[1]=='Load' else b'')
   elif m:=re.fullmatch(r'Operand\((.+)\)',x):v=operand(m[1])
   elif m:=re.fullmatch(r'Unary\(Not, Bool, Copy\((\d+)\)\)',x):v=G(m[1])+b(0x45)
   elif x=='ConstValue(1)':v=con(7)
   elif x=='SizeOf(Term(0))' and i==A:v=con(g['wasm_slot_size'])
   else:raise ValueError('unsupported assignment '+x)
   cs.append(v+S_(n));continue
  if m:=re.fullmatch(r'Store\((Place .+), (Copy\(\d+\))\)',s):cs.append(addr(m[1])+operand(m[2])+b(0x36,2,0))
  elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[.+\]\), \[(.*)\]\)',s):
   a=re.findall(r'Copy\((\d+)\)',m[3]);callee=m[2]
   need((i,callee) in [(D,C),(D,W),(C,P),(W,A),(I,F)],'unregistered original call')
   if callee==C:
    need(i==D and a[0] in pairs,'slice not a private virtual pair');a=[*pairs[a[0]],*a[1:]]
   need(len(a)==PARAM[callee],'wrong concrete function arity')
   cs.append(b''.join(G(v) for v in a)+b(0x10)+leb(IDX[callee])+S_(m[1]))
  elif m:=re.fullmatch(r'Call\((\d+), Method\(Known\((\d+)\), ItemId \{ hash: 13506221361873095196 \}, 1, \[\]\), \[\]\)',s):
   need((i,m[2]) in [(P,'1'),(A,'2')],'unregistered concrete method');callee=U if i==P else S
   cs.append(b(0x10)+leb(IDX[callee])+S_(m[1]))
  elif m:=re.fullmatch(r'Cond\(Copy\((\d+)\)\)',s):
   need((i,m[1]) in [(C,'3'),(A,'6')],'unproven nontrivial branch');cs.append(G(m[1])+b(0x04,0x40))
  elif s=='Then':continue
  elif s=='Else':
   # The original cold branch loops and dispatches element drop. It is unreachable only
   # for K7's concrete predicates. An unexpected false result traps rather than pretending
   # to destroy a nontrivial object or returning success.
   need(i in (C,A) and ':Loop' in body and ':Return(Constant(Unit, 0))' in body,'unvalidated generic cold path')
   cs.append(b(0x05,0x00,0x0b,0x00));break
  elif m:=re.fullmatch(r'Return\((.+)\)',s):cs.append(operand(m[1])+b(0x0f))
  else:raise ValueError('unsupported reachable statement '+s)
 # Declare generous local range (only a fixed frame) including shift for clear.
 nlocal=max(0,LOCALS[i]+2-PARAM[i]);return b(1)+leb(nlocal)+b(0x7f)+b''.join(cs)+b(0x00,0x0b)
def extend(core,closures,k5,k8,w,wrong=False):
 checked(w)
 base=k9.exercise_in_memory(core,k5,k8)
 g=k9.parse_shape(k5,['wasm_window_offset','wasm_start_offset','wasm_end_offset','wasm_items_offset','wasm_slot_size','wasm_iterator_size','wasm_slots_size','wasm_slot_inner','wasm_slots_alignment'])
 g.update(k9.parse_shape(k8,['wasm_tag_offset','wasm_tag_width','wasm_payload','wasm_size']))
 l=k9.Lower(g,128,160)
 bodies=[l.fn(core,k9.T),l.fn(core,k9.N),*[extfn(i,closures[i],g,wrong) for i in ORDER]]
 def ty(n):return b(0x60)+leb(n)+b(0x7f)*n+b(1,0x7f)
 return b(0,97,115,109,1,0,0,0)+sec(1,b(3)+ty(1)+ty(0)+ty(4))+sec(3,leb(len(bodies))+b(0,0)+bytes({0:1,1:0,4:2}[PARAM[i]] for i in ORDER))+sec(5,b(1,1,1,1))+sec(7,b(4)+lp(b'init')+b(0)+leb(IDX[I])+lp(b'next')+b(0,1)+lp(b'drop')+b(0)+leb(IDX[D])+lp(b'memory')+b(2,0))+sec(10,leb(len(bodies))+b''.join(lp(x) for x in bodies))

if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True)
 cap=json.loads((ROOT.parent/'k9/evidence/source.json').read_text());closures=json.loads((ROOT/'evidence/core.json').read_text());w=json.loads((ROOT.parent/'k7/evidence/resolved.json').read_text());k5=(ROOT.parent/'k5/evidence/positive.antt').read_text();k8=(ROOT.parent/'k8/evidence/positive.antt').read_text()
 # The K9 CLI first independently verifies its accepted layout receipts and both native/interpreter oracle hashes.
 import subprocess
 subprocess.run([sys.executable,str(ROOT.parent/'k9/lower.py'),str(out)],check=True)
 payload=json.loads((out/'input.json').read_text());module=extend(cap['core'],closures,k5,k8,w);fault=extend(cap['core'],closures,k5,k8,w,True)
 (out/'lifecycle.wasm').write_bytes(module)
 payload.update(nested=json.loads((ROOT/'evidence/original_edges.json').read_text()),wasm=base64.b64encode(module).decode(),wasm_sha256=sha(module),trap=base64.b64encode(fault).decode())
 (out/'lifecycle.json').write_text(json.dumps(payload))
