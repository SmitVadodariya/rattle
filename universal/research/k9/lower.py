"""Specialized lowering of two pinned typed Core bodies, not the production backend or entire program."""
import re,json,zipfile,hashlib,pathlib,sys,io,base64
N,T=3101176498261701519,8072197529895318436
HASH={N:'7996249d49852fe99415c55ffc061eec6fe3c3a70a09ff07c6e3e44e2abef64a',T:'4b50b606d5670f994942a2ede6ee96f92b6571f1f2f653350b2f6fe90ef1270a'}
def need(ok,s):
 if not ok:raise ValueError(s)
def sha(x):return hashlib.sha256(x).hexdigest()
def b(*x):return bytes(x)
def leb(x,s=False):
 if not s:need(x>=0,"unsigned LEB")
 a=[]
 while True:
  v=x&127;x>>=7
  if (not s and x==0) or (s and ((x==0 and not v&64) or (x==-1 and v&64))):return bytes(a+[v])
  a.append(v|128)
def lp(x):return leb(len(x))+x
def sec(n,x):return b(n)+lp(x)
def get(i):return b(0x20)+leb(int(i))
def set_(i):return b(0x21)+leb(int(i))
def con(n):return b(0x41)+leb(int(n),True)
def op2(x,y,op):return x+y+b(op)
def body(t,i):
 m=re.search(r'^entry=[^\n]*\titem='+str(i)+r'\t[\s\S]*?^total_statements=\d+\n',t,re.M)
 need(m is not None and sha(m[0].encode())==HASH[i],f'wrong original body {i}')
 return m[0]
def parse_shape(layout,queries):
 values={}
 for key in queries:
  m=re.search(r'^pub '+key+r' : [^\n]+ ≡ (\d+)$',layout,re.M)
  need(m is not None,f'missing verified equality {key}');values[key]=int(m[1])
 return values
class Lower:
 def __init__(self,geom,ret,tmp):
  self.g=geom;self.out=ret;self.tmp=tmp; self.loads=[]; self.calls=[]
 def loc(self,s):
  if m:=re.fullmatch(r'Copy\((\d+)\)',s):return get(m[1])
  if m:=re.fullmatch(r'Constant\((?:Usize|Unit), (\d+)\)',s):return con(m[1])
  raise ValueError('operand: '+s)
 def addr(self,p):
  m=re.fullmatch(r'Place \{ pointer: Copy\((\d+)\), ty: Term\((\d+)\), projections: \[(.*)\] \}',p)
  need(m,'place: '+p); ptr,ty,proj=int(m[1]),int(m[2]),m[3];base=get(ptr)
  if proj=='':return base
  need(self.id==N and ptr==0 and ty==3,'foreign projection root')
  for idx,n in [(0,'wasm_start_offset'),(1,'wasm_end_offset')]:
   if proj==f'Field(0, 0), Field(0, {idx})':return op2(base,con(self.g['wasm_window_offset']+self.g[n]),0x6a)
  q=re.fullmatch(r'Field\(0, 0\), Field\(0, 2\), Element\(Copy\((\d+)\)\)',proj);need(q,'unsupported dynamics: '+proj)
  return base+con(self.g['wasm_window_offset']+self.g['wasm_items_offset'])+b(0x6a)+get(q[1])+con(self.g['wasm_slot_size'])+b(0x6c,0x6a)
 def expr(self,s):
  if m:=re.fullmatch(r'Operand\((.*)\)',s):return self.loc(m[1])
  if m:=re.fullmatch(r'(AddressOf|Load)\((Place .+)\)',s):
   return self.addr(m[2])+(b(0x28,2,0) if m[1]=='Load' else b'')
  if m:=re.fullmatch(r'Binary\((Ge|Eq|Gt|Add\(Strict\)), Usize, (Copy\(\d+\)), (Copy\(\d+\)|Constant\(Usize, \d+\))\)',s):
   return op2(self.loc(m[2]),self.loc(m[3]),{'Ge':0x4f,'Eq':0x46,'Gt':0x4b,'Add(Strict)':0x6a}[m[1]])
  if s=='SizeOf(Term(0))' and self.id==T:return con(self.g['wasm_slot_size'])
  if s=='ConstValue(1)' and self.id==N:return con(7)
  if m:=re.fullmatch(r'Construct\(Term\(2\), ([01]), \[(.*)\]\)',s):
   need(self.id==N,'wrong constructed type');tag=int(m[1]);arg=m[2];need((tag==0 and not arg) or (tag==1 and re.fullmatch(r'Copy\(\d+\)',arg)), 'bad variant')
   p=con(self.out+self.g['wasm_tag_offset'])+con(tag)+b(0x36,2,0)
   if tag:p+=con(self.out+self.g['wasm_payload'])+self.loc(arg)+b(0x36,2,0)
   return p+con(self.out)
  raise ValueError('expression: '+s)
 def fn(self,t,i):
  src=body(t,i);self.id=i;cs=[];stack=[];seen=0
  for line in src.splitlines()[2:]:
   if line.startswith(('DIRECT:','METHOD:','total_statements=')):continue
   depth,s=line.split(':',1);depth=int(depth)
   if m:=re.fullmatch(r'WithStorage\((\d+),Term\(1\)\)',s):
    need(i==T and not stack,'storage must be private callee scratch');cs.append(con(self.tmp)+set_(m[1]));stack.append('storage')
   elif s=='EndStorage':need(stack.pop()=='storage','storage mismatch')
   elif s=='Block':stack.append('block');cs.append(b(0x02,0x40))
   elif s=='EndBlock':need(stack.pop()=='block','block mismatch');cs.append(b(0x0b))
   elif m:=re.fullmatch(r'Cond\((Copy\(\d+\))\)',s):stack.append('if');cs.append(self.loc(m[1])+b(0x04,0x40))
   elif s=='Then':need(stack[-1]=='if','then mismatch')
   elif s=='Else':need(stack[-1]=='if','else mismatch');cs.append(b(0x05))
   elif s=='EndCond':need(stack.pop()=='if','if mismatch');cs.append(b(0x0b))
   elif m:=re.fullmatch(r'Exit\((\d+)\)',s):
    levels=[a for a in reversed(stack) if a!='storage']; dest=[n for n,v in enumerate(levels) if v=='block'][int(m[1])]
    cs.append(b(0x0c)+leb(dest))
   elif m:=re.fullmatch(r'Assign\((\d+), (.+)\)',s):cs.append(self.expr(m[2])+set_(m[1]))
   elif m:=re.fullmatch(r'Store\((Place .+), (Copy\(\d+\))\)',s):cs.append(self.addr(m[1])+self.loc(m[2])+b(0x36,2,0))
   elif m:=re.fullmatch(r'Return\((Copy\(\d+\))\)',s):cs.append(self.loc(m[1])+b(0x0f))
   elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[Known\(0\)\]\), \[(Copy\(\d+\))\]\)',s):
    need(i==N and int(m[2])==T,'not bound original leaf');self.calls.append(int(m[2]));cs.append(self.loc(m[3])+b(0x10,0)+set_(m[1]))
   else:raise ValueError('statement: '+s)
  need(not stack,'unterminated scopes')
  # Pinned max local 18 or 20. Parameter 0; no recursion or interleaving in this test ABI.
  num={N:18,T:20}[i]
  return b(1)+leb(num)+b(0x7f)+b''.join(cs)+b(0x00,0x0b)
def lower(t,k5,k8):
 g=parse_shape(k5,['wasm_window_offset','wasm_start_offset','wasm_end_offset','wasm_items_offset','wasm_slot_size','wasm_iterator_size'])
 g.update(parse_shape(k8,['wasm_tag_offset','wasm_tag_width','wasm_payload','wasm_size']))
 need([g[k] for k in ['wasm_window_offset','wasm_start_offset','wasm_end_offset','wasm_items_offset','wasm_slot_size','wasm_iterator_size','wasm_tag_offset','wasm_tag_width','wasm_payload','wasm_size']]==[0,0,4,8,4,36,0,4,4,8],'unsupported target geometry')
 need(all(f'pub wasm_{k}_tag : tag wasm_geometry {n} ≡ some {n}' in k8 for k,n in [('none',0),('some',1)]),'wrong semantic tag map')
 a=Lower(g,128,160);callee=a.fn(t,T);caller=a.fn(t,N);need(a.calls==[T],'actual direct callee')
 # Only the harness exports memory; fixed test frame root=64, return=128, callee scratch=160 are disjoint.
 module=b(0,97,115,109,1,0,0,0)+sec(1,b(1,0x60,1,0x7f,1,0x7f))+sec(3,b(2,0,0))+sec(5,b(1,1,1,1))+sec(7,b(2)+lp(b'next')+b(0,1)+lp(b'memory')+b(2,0))+sec(10,b(2)+lp(callee)+lp(caller))
 return module
def exercise_in_memory(src,k5,k8):
 out=lower(src,k5,k8); controls=[(src.replace('Binary(Ge, Usize, Copy(2), Copy(5))','Binary(Eq, Usize, Copy(2), Copy(5))'),k5,k8),(src.replace('Constant(Usize, 64)','Constant(Usize, 63)'),k5,k8),(src,k5.replace('pub wasm_end_offset : off wasm_geometry window_ty 1 ≡ 4','pub wasm_end_offset : off wasm_geometry window_ty 1 ≡ 8'),k8),(src,k5,k8.replace('pub wasm_payload : payload_offset wasm_geometry ≡ 4','pub wasm_payload : payload_offset wasm_geometry ≡ 0'))]
 for c in controls:
  need(c!=(src,k5,k8),'ineffective mutation')
  try:lower(*c)
  except ValueError:pass
  else:raise ValueError('mutation accepted')
 return out

if __name__=='__main__':
 p=pathlib.Path(__file__).resolve().parent;root=p.parent
 cap=json.loads((p/'evidence/source.json').read_text());k5=(root/'k5/evidence/positive.antt').read_bytes();k8=(root/'k8/evidence/positive.antt').read_bytes()
 need(sha(k5)=='9e7b831ed67253659af53e7794408d5deb0d0fbb4f58a044d07e300c9b3c0a30','wrong accepted K5')
 p8=(root/'k8/evidence/positive.log').read_text()
 need('0 rejected, 0 with holes' in p8,'no clean K8 upstream result')
 need('wasm_tag_width' in (root/'k8/evidence/negative.log').read_text(),'no K8 independent negative')
 need(sha(cap['client'].encode())=='6a41ebcdbbf51e5697fe4f55440d2611cb706ff2041ceb871b221d41ea3bdc22' and sha(cap['words'].encode())=='80f2257f9b2f3f6d724cfafb99b4e4d484588fde7f1be9672552fe26ab64b304','wrong actual data')
 module=exercise_in_memory(cap['core'],k5.decode(),k8.decode());sets=[[int(v) for v in re.findall(r'(\d+)u32',row)] for row in cap['client'].splitlines() if row.strip().startswith('check([')]
 words=cap['words'].splitlines();need(len(sets)==37 and len(words)==1185 and words[0]=='0','wrong clients or oracle')
 out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True)
 (out/'original-iterator.wasm').write_bytes(module)
 (out/'input.json').write_text(json.dumps({'wasm':base64.b64encode(module).decode(),'sets':sets,'words':words[1:],'wasm_sha256':sha(module)}))
