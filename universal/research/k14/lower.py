"""Translate exact original stdout MIR, with private scalarized products (not source ABI).
Every branch, exit, store, and dynamic errno/variant comparison comes from authenticated MIR.
Only ordered, nonescaping local slots and the bounded preview1 byte sink are admitted."""
import hashlib, json, re, sys, zipfile
from pathlib import Path

IDS={
 'original-write-directly':12321358361061947506,
 'original-write-once':17222610793026859259,
 'original-io-write':12040075422713705984,
 'original-io-decode':16105679211462634247,
 'original-linux-write':3540937205583893041,
 'original-start-for':7424667509831828105,
 'original-slice-as-ptr':10896935089772091598,
 'original-slice-len':4235604310792349540,
 'original-slice-split-at':88727284822158001,
}
ARM={
 'original-write-directly':('writedirect',2), 'original-write-once':('writeonce',2),
 'original-io-write':('iowrite',2), 'original-io-decode':('iodecode',1),
 'original-linux-write':('linuxwrite',2), 'original-start-for':('startfor',2),
 'original-slice-as-ptr':('asptr',1), 'original-slice-len':('slicelen',1),
 'original-slice-split-at':('splitat',2),
}
FN={i:ARM[n] for n,i in IDS.items()}
FN[15769334811843151473]=('element_u8',2)
SCALAR=('scalar',)
REC=lambda *children:('rec',[(list(children))])
SUM=lambda *arms:('sum',list(arms))
def size(t):
 return 1 if t==SCALAR else (t[0]=='sum')+max(sum(size(x) for x in a) for a in t[1])
def offset(t, arm, field):
 assert t!=SCALAR and (t[0]=='sum' or arm==0)
 fs=t[1][arm]; assert 0<=field<len(fs)
 return fs[field],(t[0]=='sum')+sum(size(x) for x in fs[:field])
def split(s):
 depths={c:0 for c in '([{'}; ends=dict(zip(')]}','([{')); out=[];p=0
 if not s.strip():return []
 for i,c in enumerate(s):
  if c in depths:depths[c]+=1
  elif c in ends:depths[ends[c]]-=1
  elif c==',' and not any(depths.values()):out.append(s[p:i].strip());p=i+1
 assert not any(depths.values()),s
 return out+[s[p:].strip()]
def type_nodes(s,num):
 raw=split(s);out=[SCALAR]*num
 for v in raw:
  if re.fullmatch(r'Type\((Unit|Usize|Isize|NonNull|RawPointer|Bool|Int\(U(8|16|32)\))\)',v): t=SCALAR
  elif (m:=re.fullmatch(r'Named\(ItemId \{ hash: (\d+) \}, \[(.*)\]\)',v)):
   head=int(m[1]); a=[out[int(x)] for x in split(m[2])]
   if head==6443308395636350897: assert not a;t=REC(SCALAR)
   elif head==17723169604853152851:assert len(a)==1;t=SUM([],a)
   elif head==350953799906762811:assert len(a)==2;t=SUM([a[0]],[a[1]])
   elif head in (12759133523821173070,): assert a==[SCALAR];t=REC(SCALAR,SCALAR)
   elif head==6131031293254680128:assert len(a)==2;t=REC(*a)
   else:raise ValueError(v)
  elif re.fullmatch(r'(?:Impl|Const)\(.*\)',v):t=None
  elif re.fullmatch(r'(?:Param|Parameter|TypeParam)\(\d+\)',v):t=SCALAR # only authenticated generic u8 leaves
  else: raise ValueError(v)
  out.append(t)
 return out
def plain_type(p,ts):
 if m:=re.fullmatch(r'Term\((\d+)\)',p): return ts[int(m[1])]
 if re.fullmatch(r'Unit|Usize|Isize|NonNull|RawPointer|Bool|Int\(U(?:8|16|32)\)',p): return SCALAR
 raise ValueError(p)
class Lower:
 def __init__(self, n, lines):
  self.name,self.nargs=ARM[n];self.lines=lines;self.labels=[];self.stack={};self.counter=0
  terms=re.fullmatch(r'type_terms=\[(.*)\]\ttype_parameter_count=(\d+)\tentry=Start',lines[1]);assert terms
  self.ts=type_nodes(terms[1],int(terms[2]))
  hdr=lines[0].split('\t');types=split(hdr[2].removeprefix('parameters=[').removesuffix(']'))+split(hdr[4].removeprefix('variables=[').removesuffix(']'))
  self.typ=[plain_type(s,self.ts) for s in types]
  self.slots={1:REC(SCALAR,SCALAR)} if n=='original-write-directly' else {}
  self.known=[]
  for l in lines[2:]:
   if m:=re.fullmatch(r'\d+:WithStorage\((\d+),(.+)\)',l):
    k=int(m[1]);assert k not in self.slots;self.slots[k]=plain_type(m[2],self.ts)
  self.contents=[(int(i),s) for l in lines[2:] if not l.startswith(('DIRECT:','METHOD:','total_statements=')) for i,s in [l.split(':',1)]]
 def loc(self,s):
  if m:=re.fullmatch(r'Copy\((\d+)\)',s): return f'v[{m[1]}]'
  if m:=re.fullmatch(r'Constant\((?:Bool|Usize|Isize|Unit|Int\(U(?:8|16|32)\)), (\d+)\)',s):return f'scalar({m[1]}u)'
  raise ValueError('operand: '+s)
 def sc(self,p):return f'{self.loc(p)}.w[0]'
 def place(self,s):
  m=re.fullmatch(r'Place \{ pointer: Copy\((\d+)\), ty: (.+), projections: \[(.*)\] \}',s)
  assert m,s
  i=int(m[1]); base=self.slots[i]; assert base==plain_type(m[2],self.ts),s
  p=0;typ=base
  for prop in split(m[3]):
   a,f=map(int,re.fullmatch(r'Field\((\d+), (\d+)\)',prop).groups());typ,ofs=offset(typ,a,f);p+=ofs
  return f'slots[{i}]',p,typ
 def assign(self, dst, s):
  typ=self.typ[dst] if dst < len(self.typ) else SCALAR
  if m:=re.fullmatch(r'Operand\((.*)\)',s):return self.loc(m[1])
  if m:=re.fullmatch(r'(Load|VariantAt)\((Place .+)\)',s):
   v,ofs,t=self.place(m[2])
   if m[1]=='VariantAt':assert t[0]=='sum';return f'scalar({v}.w[{ofs}])'
   assert typ==t,(dst,s,typ,t)
   return f'field({v},{ofs},{size(t)})'
  if m:=re.fullmatch(r'Extract\(Copy\((\d+)\), (\d+), (\d+)\)',s):
   i,a,b=map(int,m.groups()); t,ofs=offset(self.typ[i],a,b)
   return f'field(v[{i}],{ofs},{size(t)})'
  if m:=re.fullmatch(r'Construct\((Term\(\d+\)), (\d+), \[(.*)\]\)',s):
   t=plain_type(m[1],self.ts);a=int(m[2]);args=split(m[3]);fs=t[1][a]
   assert t==typ and len(args)==len(fs),(dst,s,t,typ)
   ret=f'scalar({a}u)' if t[0]=='sum' else 'scalar(0u)'
   for i,p in enumerate(args):
    child,ofs=offset(t,a,i);ret=f'with({ret},{ofs},{size(child)},{self.loc(p)})'
   return ret
  if m:=re.fullmatch(r'Intrinsic\(WithAddr, \[Copy\(0\), Constant\(Usize, 1\)\]\)',s):
   assert self.name=='startfor';return 'scalar(1u)'
  if m:=re.fullmatch(r'Binary\((Eq|Lt|Gt|Sub\(Strict\)), (Usize|Isize), (.+)\)',s):
   l,r=map(self.sc,split(m[3])); op={'Eq':'==','Lt':'<','Gt':'>','Sub(Strict)':'-'}[m[1]]
   if m[1]=='Sub(Strict)':return f'scalar(checked_sub({l},{r}))'
   if m[2]=='Isize':l=f'(i32){l}';r=f'(i32){r}'
   return f'scalar({l}{op}{r})'
  if m:=re.fullmatch(r'Unary\(Neg, Isize, (Copy\(\d+\))\)',s):return f'scalar(0u-{self.sc(m[1])})'
  if m:=re.fullmatch(r'Cast\(Isize, (Int\(U16\)|Usize), (Copy\(\d+\))\)',s):
   return f'scalar({self.sc(m[2])}'+('&65535u' if m[1]=='Int(U16)' else '')+')'
  if m:=re.fullmatch(r'Intrinsic\(SystemCall\(write\), \[(.*)\]\)',s):
   assert self.name=='linuxwrite'
   return 'scalar((u32)write_linux_stdout_boundary('+','.join(map(self.sc,split(m[1])))+'))'
  raise ValueError('unsupported expression in '+self.name+': '+s)
 def fn(self):
  labels=[]; structures=[]; out=['V v[64]={0},slots[64]={0}; (void)slots;']
  n=0
  for i in range(self.nargs):
   if self.name=='writedirect' and i==1:out.append('slots[1]=p1;')
   else:out.append(f'v[{i}]=p{i};')
  for _,s in self.contents:
   if s=='Block':
    n+=1;labels.append(n);structures.append('Block');out.append('{')
   elif s=='EndBlock':
    assert structures.pop()=='Block';out.append(f'}} L{labels.pop()}: ;')
   elif s=='Loop':structures.append('Loop');out.append('for (;;) {')
   elif s=='EndLoop':assert structures.pop()=='Loop';out.append('}')
   elif m:=re.fullmatch(r'WithStorage\((\d+),(.+)\)',s):structures.append('Storage');out.append(f'slots[{m[1]}]=scalar(0);{{')
   elif s=='EndStorage':assert structures.pop()=='Storage';out.append('}')
   elif m:=re.fullmatch(r'Exit\((\d+)\)',s):out.append(f'goto L{labels[-1-int(m[1])]};')
   elif m:=re.fullmatch(r'Cond\((.+)\)',s): structures.append('Cond');out.append(f'if ({self.sc(m[1])})')
   elif s=='Then': assert structures[-1]=='Cond';out.append('{')
   elif s=='Else': assert structures[-1]=='Cond';out.append('} else {')
   elif s=='EndCond':assert structures.pop()=='Cond';out.append('}')
   elif m:=re.fullmatch(r'Switch\((.+)\)',s):structures.append('Switch');out.append(f'switch({self.sc(m[1])}) {{')
   elif s.startswith('Arm(') or s=='Default':
    assert structures[-1] in ('Switch','Arm')
    if structures[-1]=='Arm':out.append('break;}');structures.pop()
    structures.append('Arm')
    out.append('default:{' if s=='Default' else ''.join(f'case {int(k)}u:' for k in re.fullmatch(r'Arm\(\[(.*)\]\)',s)[1].split(','))+'{')
   elif s=='EndSwitch':
    if structures[-1]=='Arm':out.append('break;}');structures.pop()
    assert structures.pop()=='Switch';out.append('}')
   elif m:=re.fullmatch(r'Assign\((\d+), (.+)\)',s):out.append(f'v[{m[1]}]={self.assign(int(m[1]),m[2])};')
   elif m:=re.fullmatch(r'Store\((Place .+), (Copy\(\d+\))\)',s):
    v,ofs,t=self.place(m[1]);out.append(f'{v}=with({v},{ofs},{size(t)},{self.loc(m[2])});')
   elif m:=re.fullmatch(r'Return\((.+)\)',s):
    if self.name=='writedirect':out.append('*residual=slots[1];')
    out.append(f'return {self.loc(m[1])};')
   elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[.*\]\), \[(.*)\]\)',s):
    name,narg=FN[int(m[2])];arg=split(m[3]); assert len(arg)==narg
    out.append(f'v[{m[1]}]='+name+'('+','.join(map(self.loc,arg))+');')
   elif s=='Unreachable':out.append('__builtin_trap();')
   else:raise ValueError(self.name+': '+s)
  assert not structures and not labels
  used=set(re.findall(r'goto (L\d+);', '\n'.join(out)))
  out=[re.sub(r'(L\d+): ;',lambda m:m[0] if m[1] in used else '',line) for line in out]
  return '\n'.join(out+['__builtin_trap();'])

PROLOGUE=r'''
/* Generated from the authenticated MIR by lower.py. Not a public Rattle ABI. */
typedef __UINT32_TYPE__ u32;
typedef __INT32_TYPE__ i32;
typedef __UINT64_TYPE__ u64;
typedef struct {u32 w[8];} V;
extern i32 write_linux_stdout_boundary(u32 fd,u32 start,u32 len);
static V scalar(u32 a){return (V){{a}};}
static V with(V base,u32 off,u32 n,V v) {
 if(off+n>8)__builtin_trap();
 for(u32 i=0;i<n;i++)base.w[off+i]=v.w[i];
 return base;
}
static V field(V base,u32 off,u32 n) {
 V out={{0}};
 if(off+n>8)__builtin_trap();
 for(u32 i=0;i<n;i++)out.w[i]=base.w[off+i];
 return out;
}
static u32 checked_sub(u32 a,u32 b){if(a<b)__builtin_trap();return a-b;}
/* Pinned core::slice::element specializes to 1-byte u8; typed pointer provenance
 * is confined to the sole exported bounded span. One-past extent is allowed. */
static V element_u8(V ptr,V index){
 if(ptr.w[0]+index.w[0]<ptr.w[0])__builtin_trap();
 return scalar(ptr.w[0]+index.w[0]);
}
'''
EPILOGUE=r'''
/* The private test ABI packs status in the high 32 and bytes-left in the low
 * half. A semantic variant, not the still-untested memory layout of the
 * language's Result<(),Option<Errno>>. Neither bytes nor errno are rewritten. */
__attribute__((export_name("write_directly_from_original_mir")))
u64 write_directly_from_original_mir(u32 fd, u32 pos, u32 len){
 V left={0};
 V input={{pos,len}};
 u64 end=(u64)pos+len;
 if(len!=0 && (pos==0 || end>((u64)__builtin_wasm_memory_size(0)*65536u))) __builtin_trap();
 V result=writedirect(scalar(fd),input,&left);
 if(left.w[1]>len || left.w[0]!=pos+(len-left.w[1]))__builtin_trap();
 u32 status;
 if(result.w[0]==0) { status=0; if(left.w[1]!=0)__builtin_trap(); }
 else if(result.w[0]==1 && result.w[1]==0)status=65536u;
 else if(result.w[0]==1 && result.w[1]==1 && result.w[2]>=1 && result.w[2]<=65535u)status=result.w[2];
 else __builtin_trap();
 return ((u64)status<<32)|left.w[1];
}
'''
def sha(b):return hashlib.sha256(b).hexdigest()
def lower(blobs,pins):
 out=[PROLOGUE]; functions=[]
 for n,id in IDS.items():
  raw=blobs[n];assert sha(raw)==pins[n], n+' original compiler bytes differ'
  l=raw.decode().splitlines(); assert '\titem='+str(id)+'\t' in l[0]
  function,argc=ARM[n]
  args=[f'V p{i}' for i in range(argc)]
  if function=='writedirect':args.append('V *residual')
  sig=f'static V {function}('+','.join(args)+')'
  out.append(sig+';')
  functions.append(sig+'{\n'+Lower(n,l).fn()+'\n}')
 return '\n'.join(out+functions+[EPILOGUE])
def main(zipname,pinfile,dest):
 blob=Path(zipname).read_bytes()
 assert sha(blob)=='7bc3614dfe1e550e0205ccc4ed2d9ef6c83f900ff370d12112628d1e2ce829b9','not the independently reviewed K12 receipt'
 with zipfile.ZipFile(zipname) as z:
  data={n:z.read(n+'.txt') for n in IDS}
 pins=json.loads(Path(pinfile).read_text())
 c=lower(data,pins)
 for n,old,new in [
  ('original-write-directly',b'Arm([4])',b'Arm([9])'),
  ('original-write-once',b'Arm([9])',b'Arm([4])'),
  ('original-io-decode',b'Binary(Lt, Isize',b'Binary(Gt, Isize'),
  ('original-linux-write',b'SystemCall(write)',b'SystemCall(read)'),
  ('original-slice-split-at',b'Sub(Strict)',b'Add(Strict)'),
 ]:
  assert data[n].count(old)==1
  try:lower(dict(data,**{n:data[n].replace(old,new)}),pins)
  except AssertionError as e: assert 'original compiler bytes differ' in str(e)
  else:raise AssertionError('accepted mutation '+n)
 Path(dest).write_text(c)
 print('Generated exact specialized nine-body stdout closure; five MIR mutations rejected.')
if __name__=='__main__':main(*sys.argv[1:])
