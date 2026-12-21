"""Translate the authenticated plain positive formatter / fitting batch MIR paths.
Packed Count/Placing retain actual value semantics; the private C word frames are
not a target-native Rattle struct layout claim. Unsupported slow paths trap.
"""
import hashlib,json,re,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'k14'))
from lower import split, SCALAR, REC, SUM, size, offset

FNS={
 'placing-new':(18160360812239415459,'placing_new',0),
 'count-none':(1239725972395775016,'count_none',0),
 'count-get':(15336785811431414196,'count_get',1),
 'options-new':(6063726239905781757,'options_new',0),
 'printer-new':(17599237308019825074,'printer_new',1),
 'formatter-new':(10173426188050805627,'fmt_new',2),
 'formatter-is-plain':(8171173865382116848,'fmt_is_plain',1),
 'formatter-pad-integral':(2942243622767222265,'fmt_pad_integral',4),
 'formatter-write-str':(12536158588417796494,'fmt_write_str',2),
 'printer-write-str':(14921387437706735361,'printer_write_str',2),
 'printer-close-hole':(10634532670840051264,'printer_close_hole',3),
}
HELPERS={
 12044742594686781623:('slice_len',1), 12637118319752336246:('sat_add',2),
 4667275340901707615:('array128_slice',1),14679128346020601345:('slice_get_range',2),
 6711865952512193036:('str_as_bytes',1),3501930553437838718:('copy_u8_slice',3),
 12073185115459882699:('result_is_ok',1),10779586141188566898:('str_is_empty',1),
 15050151914780764558:('not_lowered2',2),
}
CALL={num:(name,narg) for num,name,narg in FNS.values()}|HELPERS
COUNT=REC(SCALAR); PLACING=REC(SCALAR)
ERRNO=REC(SCALAR); OPT_ERRNO=SUM([],[ERRNO]); RESULT_OUT=SUM([SCALAR],[OPT_ERRNO])
FMT_ERR=REC(); RESULT_FMT=SUM([SCALAR],[FMT_ERR])
RADIX=SUM([],[],[],[],[])
OPTIONS=REC(SCALAR,PLACING,SCALAR,SCALAR,SUM([],[RADIX]),COUNT,COUNT)
PRINTER=REC(SCALAR,SCALAR,SCALAR,SCALAR,RESULT_OUT,OPTIONS,RESULT_FMT)
FMT=REC(SCALAR,OPTIONS,SCALAR,SCALAR)
NAMED={6338383655237631951:OPTIONS,10777256620273839399:FMT,17468360283090852634:PRINTER,
       11919301504457869492:COUNT,16212519263479814125:PLACING,6443308395636350897:ERRNO,
       16622590252843349712:FMT_ERR,2424610293203997095:RADIX,
       17991486991580700496:REC(REC(SCALAR,SCALAR)),
       10203551555615786962:REC(SCALAR,SCALAR),11580072160094164706:REC()}
def need(ok,s):
 if not ok:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def terms(s,params):
 o=[PRINTER]+[SCALAR]*(params-1) if params else []
 for v in split(s):
  if v.startswith('Type('):t=SCALAR
  elif v.startswith('Const(') or v.startswith('Array('):t=SCALAR
  elif v.startswith('Impl('):t=SCALAR
  else:
   m=re.fullmatch(r'Named\(ItemId \{ hash: (\d+) \}, \[(.*)\]\)',v);need(m,v)
   k=int(m[1]); a=[o[int(i)] for i in split(m[2])]
   if k in NAMED:t=NAMED[k]
   elif k==17723169604853152851:t=SUM([],a)
   elif k==350953799906762811:t=SUM([a[0]],[a[1]])
   elif k in (6131031293254680128,3305559096602154326):t=REC(*a)
   elif k in (13068910171434477845,12759133523821173070):t=REC(SCALAR,SCALAR)
   else:raise ValueError(v)
  o.append(t)
 return o
def body_map(name,lines):
 if name in ('formatter-pad-integral','formatter-write-str'):
  # Keep exact first source branch, not unimplemented fallback.
  end=lines.index('0:EndCond')
  lines=lines[:end+1]
 if name=='printer-write-str':
  drop=lines.index('DIRECT:12905700357538747065')
  lines=lines[:drop-1] # split just before unsupported early-pass/Stream path
 return [(int(i),s) for l in lines if not l.startswith(('DIRECT:','METHOD:','total_statements=')) for i,s in [l.split(':',1)]]
class Lower:
 def __init__(self,name,src):
  self.name=name; _, self.cname,self.argc=FNS[name]
  h,t,*s=src.splitlines();m=re.fullmatch(r'type_terms=\[(.*)\]\ttype_parameter_count=(\d+)\tentry=Start',t);need(m,t)
  self.terms=terms(m[1],int(m[2]))
  hs=h.split('\t')
  typ=split(hs[2].removeprefix('parameters=[').removesuffix(']'))+split(hs[4].removeprefix('variables=[').removesuffix(']'))
  self.typ=[self.ty(a) for a in typ]
  self.text=body_map(name,s)
  self.slotids=set()
 def ty(self,t):
  return self.terms[int(t[5:-1])] if t.startswith('Term(') else SCALAR
 def value(self,s):
  if m:=re.fullmatch(r'Copy\((\d+)\)',s):return f'v[{m[1]}]'
  if m:=re.fullmatch(r'Constant\((?:Unit|Usize|Bool|Int\(U(?:8|32)\)), (\d+)\)',s):return f'scalar({m[1]}u)'
  raise ValueError(s)
 def num(self,s):return self.value(s)+'.w[0]'
 def place(self,s):
  m=re.fullmatch(r'Place \{ pointer: (Copy\(\d+\)), ty: (.+), projections: \[(.*)\] \}',s);need(m,s)
  p,t,pr=m.groups();typ=self.ty(t); ofs=0
  for x in split(pr):
   g=re.fullmatch(r'Field\((\d+), (\d+)\)',x);need(g,x)
   typ,n=offset(typ,*map(int,g.groups())); ofs+=n
  ptr=f'(u64*)(uptr)({self.num(p)})'
  if ofs:ptr+=f'+{ofs}u'
  return '('+ptr+')',typ
 def eval(self,s):
  if m:=re.fullmatch(r'Operand\((.*)\)',s):return self.value(m[1])
  if m:=re.fullmatch(r'Construct\((Term\(\d+\)), (\d+), \[(.*)\]\)',s):
   typ=self.ty(m[1]);a=int(m[2]);args=split(m[3]);need(len(args)==len(typ[1][a]),s)
   ret=f'scalar({a}u)' if typ[0]=='sum' else 'scalar(0u)'
   for i,arg in enumerate(args):
    t,p=offset(typ,a,i);ret=f'with({ret},{p},{size(t)},{self.value(arg)})'
   return ret
  if m:=re.fullmatch(r'Extract\(Copy\((\d+)\), (\d+), (\d+)\)',s):
   i,a,f=map(int,m.groups());typ,p=offset(self.typ[i],a,f)
   return f'field(v[{i}],{p},{size(typ)})'
  if m:=re.fullmatch(r'VariantOf\((Copy\(\d+\))\)',s):return 'scalar('+self.num(m[1])+')'
  if m:=re.fullmatch(r'(Load|AddressOf|VariantAt)\((Place .+)\)',s):
   p,t=self.place(m[2])
   if m[1]=='AddressOf':return f'scalar((uptr){p})'
   if m[1]=='VariantAt':need(t[0]=='sum',s);return f'load({p},1)'
   return f'load({p},{size(t)})'
  if m:=re.fullmatch(r'Binary\((Eq|Sub\(Strict\)|BitAnd), (Usize|Bool), (.*)\)',s):
   x,y=map(self.num,split(m[3]))
   return 'scalar('+x+{'Eq':'==','Sub(Strict)':'-','BitAnd':'&'}[m[1]]+y+')'
  if m:=re.fullmatch(r'Unary\(Not, Bool, (Copy\(\d+\))\)',s):return f'scalar(!{self.num(m[1])})'
  if s=='Intrinsic(Repeat(Term(9)), [Constant(Int(U8), 0)])' and self.name=='printer-new':
   return 'initial_zeroed_batch(batch)'
  raise ValueError(self.name+' unsupported '+s)
 def fn(self):
  out=['V v[64]={0},store[64]={0}; (void)store;']
  stack=[]; labels=[]; n=0
  out.extend(f'v[{i}]=p{i};' for i in range(self.argc))
  for depth,s in self.text:
   if m:=re.fullmatch(r'Assign\((\d+), (.+)\)',s):out.append(f'v[{m[1]}]={self.eval(m[2])};')
   elif m:=re.fullmatch(r'Store\((Place .+), (Copy\(\d+\))\)',s):
    p,t=self.place(m[1]);out.append(f'put({p},{size(t)},{self.value(m[2])});')
   elif m:=re.fullmatch(r'Return\((.+)\)',s):out.append('return '+self.value(m[1])+';')
   elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[.*\]\), \[(.*)\]\)',s):
    f,arity=CALL[int(m[2])];args=split(m[3]);need(len(args)==arity,s)
    out.append(f'v[{m[1]}]={f}('+','.join(map(self.value,args))+');')
   elif m:=re.fullmatch(r'Call\((\d+), Method\(Known\(1\), ItemId \{ hash: 5964257659085963175 \}, 0, \[\]\), \[(.*)\]\)',s):
    need(self.name=='formatter-write-str' and len(split(m[2]))==2,s)
    out.append(f'v[{m[1]}]=printer_write_str('+','.join(map(self.value,split(m[2])))+');')
   elif m:=re.fullmatch(r'WithStorage\((\d+),(.+)\)',s):
    stack.append('storage');slot=int(m[1]);need(slot not in self.slotids,s)
    self.slotids.add(slot);out.append(f'store[{slot}]=scalar(0);v[{slot}]=scalar((uptr)store[{slot}].w);{{')
   elif s=='EndStorage':need(stack.pop()=='storage',s);out.append('}')
   elif s=='Block':n+=1;labels.append(n);stack.append('block');out.append('{')
   elif s=='EndBlock':need(stack.pop()=='block',s);out.append(f'}} L{labels.pop()}: ;')
   elif m:=re.fullmatch(r'Exit\((\d+)\)',s):out.append(f'goto L{labels[-1-int(m[1])]};')
   elif m:=re.fullmatch(r'Cond\((.+)\)',s):stack.append('cond');out.append(f'if({self.num(m[1])})')
   elif s=='Then':need(stack[-1]=='cond',s);out.append('{')
   elif s=='Else':need(stack[-1]=='cond',s);out.append('}else{')
   elif s=='EndCond':need(stack.pop()=='cond',s);out.append('}')
   elif m:=re.fullmatch(r'Switch\((.+)\)',s):stack.append('switch');out.append(f'switch({self.num(m[1])}){{')
   elif s.startswith('Arm(') or s=='Default':
    if stack[-1]=='arm':out.append('break;}');stack.pop()
    need(stack[-1]=='switch',s);stack.append('arm')
    out.append('default:{' if s=='Default' else ''.join(f'case {int(k)}u:' for k in re.fullmatch(r'Arm\(\[(.*)\]\)',s)[1].split(','))+'{')
   elif s=='EndSwitch':
    if stack[-1]=='arm':out.append('break;}');stack.pop()
    need(stack.pop()=='switch',s);out.append('}')
   elif s=='Unreachable':out.append('__builtin_trap();')
   else:raise ValueError(self.name+': '+s)
  need(not stack and not labels,self.name)
  used=set(re.findall(r'goto (L\d+);','\n'.join(out)))
  out=[re.sub(r'(L\d+): ;',lambda m:m[0] if m[1] in used else '',l) for l in out]
  return '\n'.join(out+['__builtin_trap();'])
BASE=r'''
typedef __UINT64_TYPE__ u64;
typedef __UINT32_TYPE__ u32;
typedef __UINT8_TYPE__ u8;
typedef __UINTPTR_TYPE__ uptr;
typedef struct {u64 w[24];} V;
static V scalar(u64 x){return (V){{x}};}
static V load(const u64 *p,u32 n){V x={{0}};for(u32 i=0;i<n;i++)x.w[i]=p[i];return x;}
static void put(u64 *p,u32 n,V x){for(u32 i=0;i<n;i++)p[i]=x.w[i];}
static V field(V x,u32 off,u32 n){return load(x.w+off,n);}
static V with(V x,u32 off,u32 n,V f){put(x.w+off,n,f);return x;}
static V initial_zeroed_batch(u8 *b){for(u32 i=0;i<128u;i++)b[i]=0;return scalar((uptr)b);}
/* Intrinsic-equivalent specialized leaves: mode is existing contiguous u8 storage;
 * packed field semantics, typed caller and borrowed spans are pinned in MIR. */
static V slice_len(V s){return scalar(s.w[1]);}
static V sat_add(V l,V r){u64 n=l.w[0]+r.w[0];return scalar(n>0xffffffffu?0xffffffffu:n);}
static V array128_slice(V p){return (V){{*(const u64*)(uptr)p.w[0],128}};}
static V slice_get_range(V d,V r){
 if(r.w[0]>r.w[1]||r.w[1]>d.w[1])return scalar(0);
 return (V){{1,d.w[0]+r.w[0],r.w[1]-r.w[0]}};
}
static V str_as_bytes(V s){return s;}
static V copy_u8_slice(V d,V s,V unit){
 (void)unit;
 if(d.w[1]!=s.w[1])__builtin_trap();
 u8 *to=(u8*)(uptr)d.w[0];const u8 *from=(const u8*)(uptr)s.w[0];
 for(u32 i=0;i<d.w[1];i++)to[i]=from[i];
 return scalar(0);
}
static V str_is_empty(V s){return scalar(!s.w[1]);}
static V result_is_ok(V p){return scalar(!*(const u64*)(uptr)p.w[0]);}
static V not_lowered2(V a,V b){(void)a;(void)b;__builtin_trap();}
'''
END=r'''
/* Experimental frame and ASCII slice bridge, not a production struct ABI. */
static u32 admissible(V f){return (u32)fmt_is_plain(scalar((uptr)f.w)).w[0];}
__attribute__((export_name("packed_plain")))
u32 packed_plain(u32 depth,u32 plus,u32 alt,u32 width_above,u32 precision_above,u32 radix_some,u32 placing){
 if(plus>1||alt>1||radix_some>1||placing>7)__builtin_trap();
 V options=options_new();
 options.w[@PLUS]=plus;options.w[@ALT]=alt;options.w[@WIDTH]=width_above;options.w[@PREC]=precision_above;
 options.w[@RADIX]=radix_some;options.w[@PLACING]=placing;
 V f=fmt_new(scalar(1),options);f.w[@DEPTH]=depth;return admissible(f);
}
__attribute__((export_name("actual_plain_printer_batch")))
u32 actual_plain_printer_batch(u32 scratch,u32 text,u32 len,u32 tail,u32 tail_len,u32 start) {
 u32 limit=__builtin_wasm_memory_size(0)*65536u;
 if(scratch<196608u||scratch>limit-128u||start>128u||text<196608u||tail<196608u
    ||text>limit||tail>limit||len>limit-text||tail_len>limit-tail
    ||(len&&text<scratch+128u&&scratch<text+len)||(tail_len&&tail<scratch+128u&&scratch<tail+tail_len))
  __builtin_trap();
 for(u32 i=0;i<len;i++) if(((const u8*)(uptr)text)[i]>127u)__builtin_trap();
 for(u32 i=0;i<tail_len;i++) if(((const u8*)(uptr)tail)[i]>127u)__builtin_trap();
 V p=printer_new(scalar(1),(u8*)(uptr)scratch);
 p.w[@LEN]=start;
 V f=fmt_new(scalar((uptr)p.w),field(p,@OPTS,@CAP));
 V shown=fmt_pad_integral(scalar((uptr)f.w),scalar(1),scalar(0),(V){{text,len}});
 printer_close_hole(scalar((uptr)p.w),shown,(V){{tail,tail_len}});
 if(p.w[@SHOWN])__builtin_trap();
 return (u32)p.w[@LEN];
}
'''
def lower(d,pins):
 for n,v in d.items():need(sha(v)==pins[n],n+': pinned source differs')
 d={n:s.decode() for n,s in d.items()}
 need('trait_id: ItemId { hash: 5964257659085963175 }' in d['Printer-Write-impl.txt'],'wrong Write trait')
 need('methods: [Method { function: ItemId { hash: 14921387437706735361 }' in d['Printer-Write-impl.txt'],'wrong Printer slot 0')
 pre=[BASE];fun=[]
 for probe,(i,name,n) in FNS.items():
  args=[f'V p{j}' for j in range(n)]
  if name=='printer_new':args+=['u8 *batch']
  sig=f'static V {name}('+('void' if not args else ','.join(args))+')'
  pre.append(sig+';')
  fun.append(sig+'{\n'+Lower(probe,d[probe+'.txt']).fn()+'\n}')
 substitutions={'@PLUS':offset(OPTIONS,0,2)[1],'@ALT':offset(OPTIONS,0,3)[1],
  '@WIDTH':offset(OPTIONS,0,5)[1],'@PREC':offset(OPTIONS,0,6)[1],
  '@RADIX':offset(OPTIONS,0,4)[1],'@PLACING':offset(OPTIONS,0,1)[1],
  '@DEPTH':offset(FMT,0,2)[1],'@LEN':offset(PRINTER,0,2)[1],'@OPTS':offset(PRINTER,0,5)[1],
  '@CAP':size(OPTIONS),'@SHOWN':offset(PRINTER,0,6)[1]}
 tail=END
 for token,value in substitutions.items():tail=tail.replace(token,str(value))
 return '\n'.join(pre+fun+[tail])
def main(archive,pinpath,output):
 p=Path(archive)
 need(sha(p.read_bytes())=='6a052b262835410fc870ad6470d3abd60fedb9d30495edaf0eca70548674da67','wrong original capture')
 pins=json.loads(Path(pinpath).read_text())
 with zipfile.ZipFile(p) as z:d={n:z.read(n) for n in pins}
 out=lower(d,pins)
 for n,a,b in [('Options.txt',b'Bool',b'Usize'),('Printer-Write-impl.txt',b'14921387437706735361',b'5435740930952849274'),
   ('printer-write-str.txt',b'Field(0, 2)',b'Field(0, 4)'),('formatter-is-plain.txt',b'Constant(Usize, 0)',b'Constant(Usize, 1)')]:
  need(a in d[n],n)
  try:lower(dict(d,**{n:d[n].replace(a,b,1)}),pins)
  except ValueError as e:need('pinned source differs' in str(e),str(e))
  else:raise AssertionError('dirty source accepted '+n)
 Path(output).write_text(out)
 print('Compiled 11 original Formatter/Printer-path MIR bodies; rejected 4 dirty inputs.')
if __name__=='__main__':main(*sys.argv[1:])
