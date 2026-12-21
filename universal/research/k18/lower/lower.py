"""Compile original 040 u32 Display/Printer dispatch and its compiler literal pool.
The mode is the pinned decimal/positive/plain successful path. No host formatting
or guessed literal. Generic Display, padding, TLS and full program main remain separate.
"""
import hashlib,importlib.util,json,re,sys,zipfile
from pathlib import Path
p=Path(__file__).resolve().parents[2]/'k17/lower/lower.py'
spec=importlib.util.spec_from_file_location('k17lower',p)
bf=importlib.util.module_from_spec(spec);spec.loader.exec_module(bf)
k16=bf.k16
k16.NAMED[9170520492979491060]=k16.REC(k16.SCALAR)
FNS={
 'printer-begin':(6398986158624374419,'original_begin',2),
 'printer-display':(14691891135743831907,'original_display',3),
 'fmt-to-u32':(13822848562667030497,'original_fmt_u32',2),
 'integer-show':(5580029908683212514,'original_integer_show',4),
 'radix-digit-bits':(18043276710999580441,'original_radix_bits',1),
 'from-utf8':(339810007894923261,'original_from_utf8',1),
 'printer-print':(3148418081449362541,'original_print',1),
}
bf.FNS.update(FNS)
bf.CALLS.update({i:(f,n) for i,f,n in FNS.values()})
bf.CALLS.update({
 10173426188050805627:('fmt_new',2),17599237308019825074:('original_new_printer',1),12052271654397945508:('room_insert_printer',2),
 10634532670840051264:('printer_close_hole',3),13964547885837140424:('original_spell_u64',3),
 2942243622767222265:('fmt_pad_integral',4),1214687480949781502:('unsupported2',2),
 14044080659011876297:('unsupported2',2),303709280598144252:('fmt_result_is_err',1),
 9344354648608015996:('unsupported0',0),
})
NEED=bf.need
def sha(b):return hashlib.sha256(b).hexdigest()
class Lift(bf.StreamLower):
 def __init__(self, key, raw):
  if key=='printer-display':
   slot='Method(Known(1), ItemId { hash: 9541179735176873320 }, 1, [Known(3), Known(9)])'
   NEED(raw.count(slot)==1,'not compiler-selected Display slot 1')
   raw=raw.replace(slot,'Function(ItemId { hash: 13822848562667030497 }, [])')
  if key=='integer-show':
   stop='1:Assign(27, Intrinsic(Repeat(Term(8)), [Constant(Int(U8), 0)]))'
   NEED(raw.count(stop)==1,'not the pinned decimal/nondecimal split')
   pre,rest=raw.split(stop)
   NEED(pre.endswith('1:EndBlock\n') and rest.endswith('0:EndStorage\n0:Return(Copy(4))\ntotal_statements=60\n'),'wrong decimal selected region')
   raw=pre+'0:EndStorage\ntotal_statements=60\n'
  self.name=key;_,self.cname,self.argc=FNS[key]
  head,ts,*stm=raw.splitlines(); m=re.fullmatch(r'type_terms=\[(.*)\]\ttype_parameter_count=(\d+)\tentry=Start',ts);NEED(m,ts)
  self.rawterms=k16.split(m[1]);self.terms=k16.terms(m[1],int(m[2]))
  h=head.split('\t');types=k16.split(h[2].removeprefix('parameters=[').removesuffix(']'))+k16.split(h[4].removeprefix('variables=[').removesuffix(']'))
  self.typ=[self.ty(t) for t in types]; self.text=k16.body_map(key,stm); self.slotids=set()
 def eval(self,s):
  if self.name=='printer-begin' and s=='StaticPointer(ItemId { hash: 18296292993830805275 })':return 'scalar((uptr)output.w)'
  if self.name=='fmt-to-u32' and s=='Cast(Int(U32), Int(U64), Copy(7))':return 'scalar((u32)v[7].w[0])'
  if self.name=='integer-show':
   if s=='Intrinsic(Repeat(Term(13)), [Constant(Int(U8), 0)])':
    return 'zero_decimal_scratch(decimal_scratch)'
   if s=='AddressOf(Place { pointer: Copy(10), ty: Term(13), projections: [] })':
    return 'load((const u64*)(uptr)v[10].w[0],1)'
   if s=='AddressOf(Place { pointer: Copy(16), ty: Term(13), projections: [] })':
    return 'v[16]'
   if s=='StaticPointer(ItemId { hash: 6083512580731614347 })':
    return 'scalar((uptr)lit_6083512580731614347)'
   if s.startswith('ConstValue('):
    # Known type terms are offset by the 2 generic parameters for show<W>.
    i=int(s[11:-1]); m=re.fullmatch(r'Const\((\d+)\)',self.rawterms[i-2]);NEED(m,s)
    return f'scalar({m[1]}u)'
  return super().eval(s)
 def fn(self):
  s=super().fn()
  return ('u8 decimal_scratch[48];\n'+s) if self.name=='integer-show' else s

PRE=r'''
static V zero_decimal_scratch(u8* a){for(u32 i=0;i<48u;i++)a[i]=0;return scalar((uptr)a);}
static V original_spell_u64(V base,V end,V n){
 if(end.w[0]<20||end.w[0]>48||base.w[0]<16||base.w[0]+48u>(u64)__builtin_wasm_memory_size(0)*65536u)__builtin_trap();
 return scalar(spell(base.w[0],end.w[0],n.w[0]));
}
static V original_new_printer(V stream){return printer_new(stream,printer_buffer);}
static V room_insert_printer(V room,V p){
 u64* words=(u64*)(uptr)room.w[0];
 if(words[0]!=0)__builtin_trap(); /* original caller supplies a private Option::None */
 words[0]=1;put(words+1,@SIZ_PRINTER,p);return scalar((uptr)(words+1));
}
static V fmt_result_is_err(V ptr){return scalar(!result_is_ok(ptr).w[0]);}
'''
POST=r'''
__attribute__((export_name("real_040_print_value")))
void real_040_print_value(u32 value) {
 before(1);
 V room=scalar(0), ref=scalar(value);
 V prefix=(V){{(uptr)lit_9515739817512359595,@PREFIX_SIZE}};
 V suffix=(V){{(uptr)lit_9516865717419458434,@SUFFIX_SIZE}};
 V printer=original_begin(scalar((uptr)room.w),prefix);
 V shown=original_display(printer,scalar((uptr)ref.w),suffix);
 original_print(shown);
 if(room.w[0]!=1)__builtin_trap();
 done(scalar(0));
}
'''
def lower(raw,pins,lits,meta):
 for n,b in raw.items():NEED(sha(b)==pins[n],n+': wrong original declaration/body')
 p=raw['u32-Display-impl.txt'].decode()
 NEED('trait_id: ItemId { hash: 9541179735176873320 }' in p,'not Display implementation')
 NEED(re.findall(r'Method \{ function: ItemId \{ hash: (\d+) \}',p)==['2296496252393476677','13822848562667030497'],'incorrect concrete slot map')
 main=raw['original040.txt'].decode()
 NEED(main.count('StaticPointer(ItemId { hash: 9515739817512359595 })')==2 and
      main.count('StaticPointer(ItemId { hash: 9516865717419458434 })')==2 and
      main.count('Function(ItemId { hash: 14691891135743831907 }, [Known(0), Known(16)])')==2,'wrong published original main call sites')
 NEED('Const(0), Const(1), Impl(ItemId { hash: 10584687462449152261 }, [])' in main,'wrong typed 040 constants or witness')
 out=[PRE.replace('@SIZ_PRINTER',str(k16.size(k16.PRINTER)))]; fs=[]
 for id,want in {'9515739817512359595':b'','9516865717419458434':b'\n','6083512580731614347':b''}.items():
  a=lits[id];NEED(a==want and meta[id]['writable'] is False,'wrong immutable original literal '+id)
  out.append(f'static const u8 lit_{id}[]={{'+(','.join(map(str,a)) if a else '0')+'};')
 for key,(id,name,args) in FNS.items():
  body=raw[key+'.txt'].decode()
  NEED(f'\titem={id}\t' in body.splitlines()[0],key)
  sig='static V '+name+'('+','.join(f'V p{i}' for i in range(args))+')'
  out.append(sig+';');fs.append(sig+'{\n'+Lift(key,body).fn()+'\n}')
 tail=POST.replace('@PREFIX_SIZE',str(len(lits['9515739817512359595']))).replace('@SUFFIX_SIZE',str(len(lits['9516865717419458434'])))
 return '\n'.join(out+fs+[tail])
def main(capture,pins_path,stream_src,decimal_src,display_impl,print_mir,destination):
 pins=json.loads(Path(pins_path).read_text())
 NEED(sha(Path(capture).read_bytes())==pins.pop('archive'),'wrong pinned original MIR envelope')
 t=Path(stream_src).read_bytes();s=Path(decimal_src).read_bytes()
 NEED(sha(t)==pins.pop('stream_generated') and sha(s)==pins.pop('decimal_generated'),'not pinned verified K17/K15 lowerings')
 with zipfile.ZipFile(capture) as z:
  raw={name:z.read(name) for name in pins if name not in ['u32-Display-impl.txt','printer-print.txt']}
  meta=json.loads(z.read('literal-pool.json'));lits={id:bytes.fromhex(row['hex']) for id,row in meta.items()}
 raw['u32-Display-impl.txt']=Path(display_impl).read_bytes()
 raw['printer-print.txt']=Path(print_mir).read_bytes()
 code=lower(raw,pins,lits,meta)
 for k in ('printer-display.txt','fmt-to-u32.txt','integer-show.txt','original040.txt'):
  try:lower(dict(raw,**{k:raw[k]+b'\n'}),pins,lits,meta)
  except ValueError as e:NEED('wrong original' in str(e),str(e))
  else:raise AssertionError('dirty original method accepted')
 try:lower(raw,pins,dict(lits,**{'9516865717419458434':b'\r'}),meta)
 except ValueError as e:NEED('wrong immutable original literal' in str(e),str(e))
 else:raise AssertionError('dirty original literal accepted')
 Path(destination).write_text(t.decode()+'\n'+s.decode()+'\n'+code)
 print('Lowered 7 original u32 Display/Printer bodies and actual literal pool; rejected 5 changes.')
if __name__=='__main__':main(*sys.argv[1:])
