"""Translate the archived standard library's exact decimal digit MIR to C for Wasm32.
The input/output window and vetted language/system-call leaves are the only shims.
No decimal loop is written by the harness.
"""
import hashlib,json,re,sys,zipfile
from pathlib import Path
IDS={'spell':(13964547885837140424,'spell',3),'put-four':(16955574555321154302,'put4',3),'put-two':(16509057510423818418,'put2',3)}
FUN={i:(n,k) for i,n,k in IDS.values()}
FUN[1146674961938478645]=('pairs',0)
def need(valid,info):
 if not valid:raise ValueError(info)
def sha(b):return hashlib.sha256(b).hexdigest()
def split(seq):
 brace=0;i=0;out=[]
 for j,c in enumerate(seq):
  if c in '([{':brace+=1
  if c in ')]}':brace-=1
  if c==',' and brace==0:out.append(seq[i:j].strip());i=j+1
 x=seq[i:].strip()
 if x:out.append(x)
 need(brace==0,seq)
 return out
def operand(s):
 if m:=re.fullmatch(r'Copy\((\d+)\)',s):return 'v['+m[1]+']'
 if m:=re.fullmatch(r'Constant\((?:Bool|Usize|Isize|Unit|Int\(U(?:8|16|32|64)\)), (\d+)\)',s):return m[1]+'ULL'
 raise ValueError('unsupported operand: '+s)
UNSIGNED={'Usize':'U32','Int(U64)':'U64','Int(U32)':'U32','Int(U16)':'U16','Int(U8)':'U8'}
OPERATORS={'Add(Strict)':' + ','Sub(Strict)':' - ','Mul(Strict)':' * ','Ge':' >= ','Gt':' > ','Lt':' < ','Le':' <= ','Eq':' == ','Rem':' % ','Div':' / ','Div(Strict)':' / ','Rem(Strict)':' % '}
def cast(t):return UNSIGNED[t].lower()
class Lower:
 def __init__(self, record, name):
  self.record=record;self.name=name;self.contents=record.splitlines()[2:]
  self.labels=[];self.stack=[];self.n=0
  m=re.fullmatch(r'type_terms=\[(.*)\]\ttype_parameter_count=0\tentry=Start',record.splitlines()[1]);need(m,record[:200]);self.types=split(m[1])
 def place(self,p):
  m=re.fullmatch(r'Place \{ pointer: Copy\((\d+)\), ty: (Int\(U8\)|Term\(\d+\)), projections: \[(.*)\] \}',p);need(m,p)
  base,t,proj=m.groups()
  if t=='Int(U8)':need(not proj,p);return f'v[{base}]'
  ident=int(t[5:-1]);q=re.fullmatch(r'Array\((\d+), (\d+)\)',self.types[ident]);need(q,p)
  need(self.types[int(q[1])]=='Type(Int(U8))',p);lim=int(re.fullmatch(r'Const\((48|200)\)',self.types[int(q[2])])[1]);
  if not proj:return f'v[{base}]'
  e=re.fullmatch(r'Element\((Copy\(\d+\))\)',proj);need(e,p)
  return f'index_addr(v[{base}],{operand(e[1])},{lim}u)'
 def expr(self,s):
  if m:=re.fullmatch(r'(AddressOf|Load)\((Place .+)\)',s):
   p=self.place(m[2]);return p if m[1]=='AddressOf' else f'load_byte({p})'
  if m:=re.fullmatch(r'Extract\(Copy\((\d+)\), 0, ([01])\)',s):return ('v' if m[2]=='0' else 'q')+f'[{m[1]}]'
  if m:=re.fullmatch(r'Operand\((Copy\(\d+\)|Constant\(.*\))\)',s):return operand(m[1])
  if m:=re.fullmatch(r'Binary\((.+?), (Usize|Int\(U(?:8|16|32|64)\)), (.*)\)',s):
   k,t,a=m.groups();l,r=map(operand,split(a));op=OPERATORS[k]
   return '('+cast(t)+')('+l+op+r+')'
  if m:=re.fullmatch(r'Cast\((Usize|Int\(U(?:8|16|32|64)\)), (Usize|Int\(U(?:8|16|32|64)\)), (Copy\(\d+\))\)',s):
   return '('+cast(m[2])+')'+operand(m[3])
  raise ValueError(self.name+' '+s)
 def translate(self):
  out=['u64 v[64]={p0,p1,p2},q[64]={0}; (void)q;']
  for line in self.contents:
   if line.startswith(('DIRECT:','METHOD:','total_statements=')):continue
   _,s=line.split(':',1)
   if m:=re.fullmatch(r'Assign\((\d+), Construct\(Term\(2\), 0, \[(Copy\(1\)), (Copy\(2\))\]\)\)',s):
    need(self.name=='spell',s);out.append(f'v[{m[1]}]={operand(m[2])};q[{m[1]}]={operand(m[3])};')
   elif m:=re.fullmatch(r'Assign\((\d+), (.+)\)',s):out.append(f'v[{m[1]}]={self.expr(m[2])};')
   elif m:=re.fullmatch(r'Store\((Place .+), (Copy\(\d+\))\)',s):out.append(f'store_byte({self.place(m[1])},{operand(m[2])});')
   elif m:=re.fullmatch(r'Return\((.+)\)',s):out.append('return '+operand(m[1])+';')
   elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[.*\]\), \[(.*)\]\)',s):
    fname,narg=FUN[int(m[2])];args=split(m[3]);need(len(args)==narg,s)
    out.append(f'v[{m[1]}]='+fname+'('+','.join(map(operand,args))+');')
   elif s=='Loop':self.n+=1;self.labels.append(self.n);self.stack.append('loop');out.append('for(;;){')
   elif s=='EndLoop':need(self.stack.pop()=='loop',s);out.append(f'}} L{self.labels.pop()}: ;')
   elif s=='Block':self.n+=1;self.labels.append(self.n);self.stack.append('block');out.append('{')
   elif s=='EndBlock':need(self.stack.pop()=='block',s);out.append(f'}} L{self.labels.pop()}: ;')
   elif m:=re.fullmatch(r'Exit\((\d+)\)',s):out.append(f'goto L{self.labels[-1-int(m[1])]};')
   elif m:=re.fullmatch(r'Cond\((.+)\)',s):self.stack.append('cond');out.append(f'if({operand(m[1])})')
   elif s=='Then':need(self.stack[-1]=='cond',s);out.append('{')
   elif s=='Else':need(self.stack[-1]=='cond',s);out.append('}else{')
   elif s=='EndCond':need(self.stack.pop()=='cond',s);out.append('}')
   elif s=='Unreachable':out.append('__builtin_trap();')
   elif s=='Break':need('loop' in self.stack,s);out.append('break;')
   elif s=='Continue':need('loop' in self.stack,s);out.append('continue;')
   else:raise ValueError(self.name+' '+s)
  need(not self.labels and not self.stack,self.name)
  used=set(re.findall(r'goto (L\d+);','\n'.join(out)))
  out=[re.sub(r'(L\d+): ;',lambda m:m[0] if m[1] in used else '',line) for line in out]
  return '\n'.join(out+['__builtin_trap();'])

BASE=r'''
/* Mechanically lowered original @STD digest-pinned decimal code and actual
 * read-only-data initializer. Only an experimental WASM32 export ABI. */
typedef __UINT64_TYPE__ u64;
typedef __UINT32_TYPE__ u32;
typedef __UINT16_TYPE__ u16;
typedef __UINT8_TYPE__ u8;
typedef __UINTPTR_TYPE__ uptr;
static const u8 table[200]={@TABLE};
static u64 pairs(void){return (uptr)table;}
static u32 index_addr(u64 base,u64 idx,u32 limit){
 if(idx>=limit||base+(u64)limit>((u64)__builtin_wasm_memory_size(0)<<16))__builtin_trap();
 return (u32)(base+idx);
}
static u8 load_byte(u64 a){return *((const u8*)(uptr)a);}
static void store_byte(u64 a,u64 x){*(u8*)(uptr)a=(u8)x;}
'''
END=r'''
__attribute__((export_name("original_decimal_spell")))
u32 original_decimal_spell(u32 window,u32 end,u64 n){
 if(window<131072u||end<20u||end>48u||(u64)window+48u>((u64)__builtin_wasm_memory_size(0)<<16))__builtin_trap();
 return (u32)spell(window,end,n);
}
'''
def lower(data,table,symbols,pins):
 need(sha(table)==pins['pairs.raw'],'not original linked static bytes')
 need(symbols.decode().splitlines().count('F\t1146674961938478645\tstd::third_party::digits::decimal::PAIRS')==1,'not original PAIRS accessor')
 o=[BASE.replace('@TABLE',','.join(map(str,table)))]; bodies=[]
 for f,(id,n,cnt) in IDS.items():
  body=data[f];need(sha(body)==pins[f+'.txt'],f+': original MIR digest differs')
  record=body.decode();need(f'\titem={id}\tparameters=[NonNull, Usize, Int(U64)]' in record.splitlines()[0],f)
  sig='static u64 '+n+'(u64 p0,u64 p1,u64 p2)'
  o.append(sig+';');bodies.append(sig+'{\n'+Lower(record,n).translate()+'\n}')
 return '\n'.join(o+bodies+[END])
def main(zipname,pinfile,output):
 src=Path(zipname).read_bytes()
 need(sha(src)=='669a847e08947d6db598d44faafff1f2ca3d9a8daceac8abeb76e669dafc6e92','invalid archive')
 with zipfile.ZipFile(zipname) as z:
  data={n:z.read(n+'.txt') for n in IDS}
  table=z.read('pairs.raw');symbols=z.read('std.symbols.tsv')
 pins=json.loads(Path(pinfile).read_text())
 c=lower(data,table,symbols,pins)
 for f,a,b in [('spell',b'10000',b'10001'),('put-four',b'100',b'99'),('put-two',b'1146674961938478645',b'1146674961938478644')]:
  need(a in data[f],f)
  try:lower(dict(data,**{f:data[f].replace(a,b,1)}),table,symbols,pins)
  except ValueError as e: need('original MIR digest differs' in str(e),str(e))
  else: raise AssertionError('accepted unpinned MIR in '+f)
 try:lower(data,table[:-1]+b'8',symbols,pins)
 except ValueError as e:need('not original linked static bytes' in str(e),str(e))
 else:raise AssertionError('accepted wrong digit table')
 Path(output).write_text(c)
 print('Compiled all three authentic decimal MIR bodies; 3 MIR substitutions and 1 modified static table rejected.')
if __name__=='__main__':main(*sys.argv[1:])
