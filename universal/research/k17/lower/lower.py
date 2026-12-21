"""Mechanically lower exact original stdout lifecycle MIR to Wasm32 value frames.
No production object layout or general concurrency: only an unshared, non-reentrant
instance with a checked one-owner lock token. Every slow/foreign lock path traps.
"""
import hashlib,importlib.util,json,re,sys,zipfile
from pathlib import Path
p=Path(__file__).resolve().parents[2]/'k16/lower/lower.py'
spec=importlib.util.spec_from_file_location('k16lower',p)
k16=importlib.util.module_from_spec(spec);spec.loader.exec_module(k16)
split,SCALAR,REC,SUM,size,offset=k16.split,k16.SCALAR,k16.REC,k16.SUM,k16.size,k16.offset
need=k16.need
def sha(b):return hashlib.sha256(b).hexdigest()
STATE=REC(SCALAR,SCALAR,SCALAR,SCALAR) # Original order as typed fields, not physical Rust order.
MUTEX=REC(SCALAR,STATE)
STREAM=REC(SCALAR,MUTEX,SCALAR,SCALAR,SCALAR)
GUARD=REC(SCALAR,SCALAR)
ORDER=SUM([],[],[],[],[])
k16.NAMED.update({11633048557894063129:STATE,2721710417307369412:STREAM,
  11584940831286965854:GUARD,4420099036875021789:MUTEX,12248625150344664038:REC(),
  16895265777347366266:SCALAR,14821062312985447547:SCALAR,11007794841556484086:REC(SCALAR),
  290571992615018878:ORDER,8566442262093743426:REC(),1311710321093129941:REC(SCALAR)})
FNS={
 'stream-new':(17134835982429122402,'stream_new',1),
 'stream-enter':(10982413707411633646,'stream_enter',1),
 'stream-split':(3017136740259822557,'stream_split',2),
 'stream-keep':(10633816997505012058,'stream_keep',3),
 'stream-write-pending':(5448059125796859676,'stream_write_pending',2),
 'stream-write-all':(9857523531983388324,'stream_write_all',2),
 'stream-flush':(16609109934822705195,'stream_flush',1),
 'stream-start-buffering':(9463513108317123506,'stream_start',1),
 'stream-stop-buffering':(10677673008247519158,'stream_stop',1),
 'printer-pass-on':(1184910020293229829,'printer_pass_on',1),
 'printer-finish':(3269731077392064031,'printer_finish',1),
 'mutex-lock':(2023292947270488175,'mutex_lock',1),
 'mutex-try-lock':(14277329169035274085,'mutex_try_lock',1),
 'mutex-deref-mut':(6369946605945090475,'mutex_deref_mut',1),
 'mutex-drop-guard':(16898846068719680800,'mutex_drop_guard',1),
 'enter-main':(18098866507862808553,'enter_main',1),
 'leave-main':(7110896757933255108,'leave_main',1),
}
CALLS={n:(fn,count) for n,fn,count in FNS.values()}|{
 5589149968923076498:('atomic_store_release',3),2811030894051787409:('atomic_load_acquire',2),
 8549296969416958850:('mutex_new_narrow',1),14013019574261338225:('zero_atomic',0),
 9089136217467002673:('own_token',1),8114751711446293590:('give_token',1),
 17268009260256886570:('mutex_deref_mut',1),4381750642609499913:('try_guard_narrow',1),
 9433180169525657562:('option_guard_or_error',2),12321358361061947506:('original_direct_write',2),
 4235604310792349540:('slice_len',1),88727284822158001:('split_slice_u8',2),
 2510634717514167258:('try_split_slice_u8',2),13228502732361835568:('array1024_slice',1),
 4667275340901707615:('array1024_slice',1),12637118319752336246:('sat_add',2),
 8202017653995594425:('sat_sub_u32',2),14679128346020601345:('slice_get_range',2),
 11410342553431026427:('unwrap_slice',2),3501930553437838718:('copy_u8_slice',3),
 13968316988013438435:('take_slice',1),3825550655791247185:('slice_head',2),
 12073185115459882699:('result_is_ok',1),
 # Contended/re-entrant/TLS/park and original Printer long-path contracts are
 # intentionally not approximated. Any attempted use fails before returning.
 15019576710993507789:('unsupported1',1),4268561650924189633:('unsupported1',1),
 4054837394537244556:('unsupported2',2),12588460994326917543:('unsupported0',0),
 1186260614076861580:('unsupported1',1),12784054876638606443:('unsupported1',1),
}
class StreamLower(k16.Lower):
 def __init__(self,name,raw):
  self.name=name;_,self.cname,self.argc=FNS[name]
  head,t,*body=raw.splitlines()
  m=re.fullmatch(r'type_terms=\[(.*)\]\ttype_parameter_count=(\d+)\tentry=Start',t);need(m,t)
  self.rawterms=split(m[1]);self.terms=k16.terms(m[1],int(m[2]))
  if int(m[2])!=0:
   need(name.startswith('mutex-') and int(m[2])==1,name)
   self.terms[0]=STATE
  hs=head.split('\t')
  typ=split(hs[2].removeprefix('parameters=[').removesuffix(']'))+split(hs[4].removeprefix('variables=[').removesuffix(']'))
  self.typ=[self.ty(a) for a in typ]
  self.text=k16.body_map(name,body)
  self.slotids=set()
 def value(self,s):
  if m:=re.fullmatch(r'Constant\(Int\(U64\), (\d+)\)',s):return f'scalar({m[1]}ULL)'
  return super().value(s)
 def eval(self,s):
  if m:=re.fullmatch(r'Binary\((Gt|Lt|Le|Ge|Ne|Eq|Sub\(Strict\)), (Usize|Int\(U(?:8|32|64)\)), (.*)\)',s):
   a,b=map(self.num,split(m[3]))
   op={'Gt':'>','Lt':'<','Le':'<=','Ge':'>=','Ne':'!=','Eq':'==','Sub(Strict)':'-'}[m[1]]
   if op=='-':return f'checked_word_sub({a},{b})'
   return f'scalar({a}{op}{b})'
  if m:=re.fullmatch(r'ConstValue\((\d+)\)',s):
   k=int(m[1]);t=re.fullmatch(r'Const\((\d+)\)',self.rawterms[k]);need(t,s);return f'scalar({t[1]}u)'
  if s=='Intrinsic(Repeat(Term(6)), [Constant(Int(U8), 0)])' and self.name=='stream-new':
   return 'initialize_1024(storage1024)'
  if s=='StaticPointer(ItemId { hash: 18296292993830805275 })' and self.name in ('enter-main','leave-main'):
   return 'scalar((uptr)output.w)'
  if m:=re.fullmatch(r'AddressOf\(Place \{ pointer: (Copy\(\d+\)), ty: Int\(U8\), projections: \[Further\((Copy\(\d+\))\)\] \}\)',s):
   return f'byte_offset({self.num(m[1])},{self.num(m[2])})'
  if m:=re.fullmatch(r'Load\(Place \{ pointer: (Copy\(\d+\)), ty: Int\(U8\), projections: \[\] \}\)',s):
   return f'load_u8_at({self.num(m[1])})'
  if s=='AddressOf(Place { pointer: Copy(0), ty: Term(0), projections: [Field(0, 0)] })' and self.name=='printer-pass-on':
   return 'load((const u64*)(uptr)v[0].w[0],1)' # byte array borrow: actual byte-buffer base, not handle address
  return super().eval(s)
 def fn(self):
  out=['V v[64]={0},slots[64]={0}; (void)slots;']
  stack=[]; labels=[]; n=0
  out.extend(f'v[{i}]=p{i};' for i in range(self.argc))
  for depth,s in self.text:
   if m:=re.fullmatch(r'Assign\((\d+), (.+)\)',s):out.append(f'v[{m[1]}]={self.eval(m[2])};')
   elif m:=re.fullmatch(r'Store\((Place .+), (Copy\(\d+\)|Constant\(.+\))\)',s):
    p,t=self.place(m[1]);out.append(f'put({p},{size(t)},{self.value(m[2])});')
   elif m:=re.fullmatch(r'Return\((.+)\)',s):out.append('return '+self.value(m[1])+';')
   elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[.*\]\), \[(.*)\]\)',s):
    f,arity=CALLS[int(m[2])];args=split(m[3]);need(len(args)==arity,s)
    out.append(f'v[{m[1]}]={f}('+','.join(map(self.value,args))+');')
   elif m:=re.fullmatch(r'WithStorage\((\d+),(.+)\)',s):
    stack.append('storage');slot=int(m[1]);need(slot not in self.slotids,s)
    self.slotids.add(slot);out.append(f'slots[{slot}]=scalar(0);v[{slot}]=scalar((uptr)slots[{slot}].w);{{')
   elif s=='EndStorage':need(stack.pop()=='storage',s);out.append('}')
   elif s in ('Block','Loop'):
    n+=1;labels.append(n);stack.append(s);out.append('{' if s=='Block' else 'for(;;){')
   elif s in ('EndBlock','EndLoop'):
    need(stack.pop()==s[3:],s);out.append(f'}} L{labels.pop()}: ;')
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
extern u64 write_directly_from_original_mir(u32,u32,u32);
extern u32 original_decimal_spell(u32,u32,u64);
static V output;
static u8 stream_buffer[1024], printer_buffer[128];
static u32 busy, initialized, ended;
static V unsupported0(void){__builtin_trap();}
static V unsupported1(V a){(void)a;__builtin_trap();}
static V unsupported2(V a,V b){(void)a;(void)b;__builtin_trap();}
static V atomic_store_release(V p,V value,V order){
 if(order.w[0]!=1||value.w[0]>0xffffffffu)__builtin_trap();
 /* Non-shared target memory: this is the original Release transition restricted
  * to one non-reentrant owner. Shared memory/threads are not a supported target. */
 __atomic_store_n((u64*)(uptr)p.w[0],value.w[0],__ATOMIC_RELEASE);return scalar(0);
}
static V atomic_load_acquire(V p,V order){
 if(order.w[0]!=2)__builtin_trap();
 return scalar(__atomic_load_n((const u64*)(uptr)p.w[0],__ATOMIC_ACQUIRE));
}
static V checked_word_sub(u64 a,u64 b){if(a<b)__builtin_trap();return scalar(a-b);}
static V zero_atomic(void){return scalar(0);}
static V byte_offset(u64 base,u64 idx){
 if(base<16u||base+idx>=(u64)__builtin_wasm_memory_size(0)*65536u)__builtin_trap();
 return scalar(base+idx);
}
static V load_u8_at(u64 p){return scalar(*(const u8*)(uptr)p);}
static V initialize_1024(u8* data){
 for(u32 i=0;i<1024u;i++)data[i]=0;
 return scalar((uptr)data);
}
static V mutex_new_narrow(V st){return with(scalar(0),1,4,st);}
static V own_token(V p){
 u64* state=(u64*)(uptr)p.w[0];
 if(!busy||*state!=0u)__builtin_trap();
 *state=1u;return scalar(0);
}
static V give_token(V p){
 u64* state=(u64*)(uptr)p.w[0];
 if(!busy||*state!=1u)__builtin_trap();
 *state=0u;return scalar(0);
}
static V try_guard_narrow(V p){
 if(*(const u64*)(uptr)p.w[0]!=0)return scalar(0);
 own_token(p);
 return (V){{1,p.w[0],p.w[0]+sizeof(u64)}};
}
static V option_guard_or_error(V opt,V err){
 (void)err;
 if(opt.w[0]==1)return (V){{0,opt.w[1],opt.w[2]}};
 return scalar(1);
}
static V array1024_slice(V p){return (V){{*(const u64*)(uptr)p.w[0],1024}};}
static V sat_sub_u32(V a,V b){return scalar(a.w[0]>b.w[0]?a.w[0]-b.w[0]:0);}
static V unwrap_slice(V x,V u){(void)u;if(x.w[0]!=1)__builtin_trap();return field(x,1,2);}
static V split_slice_u8(V s,V midpoint){
 if(midpoint.w[0]>s.w[1])__builtin_trap();
 return (V){{s.w[0],midpoint.w[0],s.w[0]+midpoint.w[0],s.w[1]-midpoint.w[0]}};
}
static V try_split_slice_u8(V s,V midpoint){
 return midpoint.w[0]<=s.w[1]?with(scalar(1),1,4,split_slice_u8(s,midpoint)):scalar(0);
}
static V take_slice(V p){
 u64* a=(u64*)(uptr)p.w[0];V x=load(a,2);a[0]=1;a[1]=0;return x;
}
static V slice_head(V bound,V span){
 if(bound.w[0]>span.w[1])__builtin_trap();
 return (V){{span.w[0],bound.w[0]}};
}
static V original_direct_write(V fd,V p){
 u64 *span=(u64*)(uptr)p.w[0];u32 n=(u32)span[1];
 u64 r=write_directly_from_original_mir((u32)fd.w[0],(u32)span[0],n);
 u32 final=(u32)r,status=(u32)(r>>32);
 if(final>n)__builtin_trap();
 span[0]+=n-final;span[1]=final;
 if(status==0)return scalar(0);
 if(status==65536u)return scalar(1); /* Err(None) */
 return (V){{1,1,status}}; /* Err(Some(Errno)) */
}
'''
END=r'''
static V ptr(void){return scalar((uptr)output.w);}
static void before(u32 require_started){
 if(busy||ended||initialized!=require_started)__builtin_trap();
 busy=1;
}
static u32 result_status(V r){
 if(r.w[0]==0)return 0;
 if(r.w[0]!=1||r.w[1]>1)__builtin_trap();
 return r.w[1]?(u32)r.w[2]:65536u;
}
static u32 done(V r){
 if(output.w[@LOCK]!=0||output.w[@HOLDS]!=0||output.w[@STATE]==2)__builtin_trap();
 busy=0;return result_status(r);
}
static void external(u32 p,u32 n){
 u64 ceiling=(u64)__builtin_wasm_memory_size(0)*65536u;
 if(p<196608u||p+(u64)n>ceiling)__builtin_trap();
}
__attribute__((export_name("start_real_stdout")))
void start_real_stdout(void){
 before(0);output=stream_new(scalar(1),stream_buffer);
 enter_main(scalar(0));initialized=1;done(scalar(0));
}
__attribute__((export_name("write_real_stream")))
u32 write_real_stream(u32 offset,u32 len){
 external(offset,len);before(1);return done(stream_write_all(ptr(),(V){{offset,len}}));
}
__attribute__((export_name("flush_real_stream")))
u32 flush_real_stream(void){before(1);return done(stream_flush(ptr()));}
__attribute__((export_name("leave_real_stdout")))
u32 leave_real_stdout(u32 status){
 if(status>255u)__builtin_trap();
 before(1);V r=leave_main(scalar(status));ended=1;done(scalar(0));return (u32)r.w[0];
}
__attribute__((export_name("stream_state")))
u64 stream_state(void){
 if(busy||!initialized)__builtin_trap();
 return output.w[@STATE]|(output.w[@START]<<8)|(output.w[@END]<<24)|(output.w[@BUFFER]<<48);
}
__attribute__((export_name("real_printer_hole")))
u32 real_printer_hole(u32 digits,u32 digits_len,u32 suffix,u32 suffix_len) {
 external(digits,digits_len);external(suffix,suffix_len);before(1);
 if(digits_len>128u||suffix_len>128u-digits_len)__builtin_trap();
 for(u32 i=0;i<digits_len;i++)if(((const u8*)(uptr)digits)[i]>127u)__builtin_trap();
 for(u32 i=0;i<suffix_len;i++)if(((const u8*)(uptr)suffix)[i]>127u)__builtin_trap();
 V p=printer_new(ptr(),printer_buffer);
 V f=fmt_new(scalar((uptr)p.w),field(p,@OPTIONS,@OPTIONS_SIZE));
 V status=fmt_pad_integral(scalar((uptr)f.w),scalar(1),scalar(0),(V){{digits,digits_len}});
 printer_close_hole(scalar((uptr)p.w),status,(V){{suffix,suffix_len}});
 return done(printer_finish(scalar((uptr)p.w)));
}
'''
def lower(d,pins):
 for n,s in d.items():need(sha(s)==pins[n],n+': dirty MIR or declaration')
 need(b'Repr { orders: [[1, 0, 2, 3]]' in d['State.txt'],'required original State order')
 need(b'Const(1024)' in d['State.txt'],'not the original 1024-byte buffer')
 need(b'17268009260256886570' in d['stream-enter.txt'],'wrong deref witness')
 define=[BASE]; bodies=[]
 for x,(i,fn,n) in FNS.items():
  body=d[x+'.txt'].decode();need(f'\titem={i}\t' in body.splitlines()[0],x)
  args=[f'V p{i}' for i in range(n)]
  if x=='stream-new':args+=['u8 *storage1024']
  sig=f'static V {fn}('+','.join(args)+')';define.append(sig+';')
  bodies.append(sig+'{\n'+StreamLower(x,body).fn()+'\n}')
 def so(i):return offset(STREAM,0,i)[1]
 state=so(1)+offset(MUTEX,0,1)[1]
 t=END
 for sym,i in {'@LOCK':so(1),'@HOLDS':state,'@STATE':so(4),'@START':state+offset(STATE,0,2)[1],
   '@END':state+offset(STATE,0,3)[1],'@BUFFER':so(3),'@OPTIONS_SIZE':size(k16.OPTIONS),
   '@OPTIONS':offset(k16.PRINTER,0,5)[1]}.items():t=t.replace(sym,str(i))
 return '\n'.join(define+bodies+[t])
def main(zipname,pinpath,k16c,destination):
 p=Path(zipname);pins=json.loads(Path(pinpath).read_text());need(sha(p.read_bytes())==pins.pop('archive'), 'not the authenticated original archive')
 k16src=Path(k16c).read_bytes();need(sha(k16src)==pins.pop('k16_generated'), 'not archived K16 formatter')
 with zipfile.ZipFile(p) as z:d={n:z.read(n) for n in pins}
 good=lower(d,pins)
 for n,a,b in [('State.txt',b'1024',b'1023'),('stream-split.txt',b'Constant(Int(U8), 10)',b'Constant(Int(U8), 13)'),
  ('stream-write-pending.txt',b'Constant(Int(U32), 2)',b'Constant(Int(U32), 1)'),
  ('leave-main.txt',b'18296292993830805275',b'18296292993830805276'),
  ('mutex-drop-guard.txt',b'8114751711446293590',b'8114751711446293589')]:
  need(a in d[n],n)
  try:lower(dict(d,**{n:d[n].replace(a,b,1)}),pins)
  except ValueError as e:need('dirty MIR' in str(e),str(e))
  else:raise AssertionError('accepted dirty source '+n)
 Path(destination).write_text(k16src.decode()+'\n'+good)
 print('Lowered 17 authenticated original Stream/Printer/lifecycle bodies; rejected five dirty inputs.')
if __name__=='__main__':main(*sys.argv[1:])
