"""Lower the compiler-emitted actual 040 main and one real source mutant.
The two imported Core Wasm components are authenticated K10's actual iterator/
destroy closure and L2's actual scalar arithmetic. The host only copies bounded
fixed-width ABI buffers between their respective memories.
"""
import hashlib,importlib.util,json,re,sys,zipfile
from pathlib import Path
p=Path(__file__).resolve().parents[2]/'k18/lower/lower.py'
spec=importlib.util.spec_from_file_location('k18lower',p)
last=importlib.util.module_from_spec(spec);spec.loader.exec_module(last)
bf=last.bf;k16=bf.k16
NEED=bf.need;REC=k16.REC;SCALAR=k16.SCALAR
k16.NAMED.update({16244485790740137073:REC(*[SCALAR]*9),17940755541278097690:REC(SCALAR)})
bf.FNS.update({'original-main':(8458975179992508802,'actual_main_body',0),'mutant-main':(8458975179992508802,'mutant_main_body',0)})
bf.CALLS.update({
 13964988360723914664:('original_core_into_iter',1),3101176498261701519:('original_core_next',1),
 8449337010140951690:('original_core_drop_iterator',1),18040728046047335837:('original_scalar',2),
 11887117572019382255:('original_wrap_mul',2),9782134879525959944:('original_wrap_add',2),
 7988871752271903412:('original_option_printer_drop',1),
})
def sha(b):return hashlib.sha256(b).hexdigest()
class Main(bf.StreamLower):
 def __init__(self,n,raw):
  super().__init__(n,raw)
  NEED(self.typ[3]==SCALAR,'original array handle expected as terms')
  self.terms[2]=REC(*[SCALAR]*7)
  # For array value only: logical copied by value into consuming K10 iterator.
  self.typ[3]=self.terms[2]
 def value(self,s):
  if m:=re.fullmatch(r'Constant\(Int\(I32\), (\d+)\)',s):return f'scalar({m[1]}u)'
  return super().value(s)
 def eval(self,s):
  if m:=re.fullmatch(r'StaticPointer\(ItemId \{ hash: (9515739817512359595|9516865717419458434) \}\)',s):
   return 'scalar((uptr)lit_'+m[1]+')'
  if m:=re.fullmatch(r'Binary\((Lt|Add\(Wrapping\)), Int\(I32\), (.*)\)',s):
   a,b=map(self.num,k16.split(m[2]))
   if m[1]=='Lt':return f'scalar((i32)(u32){a}<(i32)(u32){b})'
   return f'scalar((u32){a}+(u32){b})'
  return super().eval(s)
 def fn(self):
  return super().fn().replace('V v[64]={0},slots[64]={0};','V v[96]={0},slots[96]={0};')
BASE=r'''
typedef __INT32_TYPE__ i32;
__attribute__((import_module("rattle_verified_core"), import_name("into_iter")))
extern void core_init(const u32 *array,u32 *iterator);
__attribute__((import_module("rattle_verified_core"), import_name("next")))
extern void core_next(u32 *iterator,u32 *option);
__attribute__((import_module("rattle_verified_core"), import_name("drop")))
extern void core_drop(u32 *iterator);
__attribute__((import_module("rattle_verified_core"), import_name("scalar")))
extern u32 core_scalar(u32 a,u32 b);
static V original_core_into_iter(V a){
 u32 src[7],it[9];
 for(u32 i=0;i<7;i++)src[i]=(u32)a.w[i];
 core_init(src,it);
 if(it[0]!=0||it[1]!=7)__builtin_trap();
 V out=scalar(0);for(u32 i=0;i<9;i++)out.w[i]=it[i];return out;
}
static V original_core_next(V p){
 u64 *raw=(u64*)(uptr)p.w[0];u32 it[9],result[2]={0,0};
 for(u32 i=0;i<9;i++)it[i]=(u32)raw[i];
 if(it[0]>it[1]||it[1]>7)__builtin_trap();
 const u32 start=it[0],end=it[1];
 core_next(it,result);
 if(result[0]>1||it[1]!=end||(result[0]==0)!=(start==end)||it[0]!=start+result[0])__builtin_trap();
 for(u32 i=0;i<9;i++)raw[i]=it[i];
 return result[0]?(V){{1,result[1]}}:scalar(0);
}
static V original_core_drop_iterator(V p){
 u64 *raw=(u64*)(uptr)p.w[0];u32 it[9];
 for(u32 i=0;i<9;i++)it[i]=(u32)raw[i];
 if(it[0]>it[1]||it[1]>7)__builtin_trap();
 core_drop(it);
 if(it[0]!=it[1])__builtin_trap();
 for(u32 i=0;i<9;i++)raw[i]=it[i];
 return scalar(0);
}
static V original_scalar(V x,V y){return scalar(core_scalar((u32)x.w[0],(u32)y.w[0]));}
'''
END=r'''
__attribute__((export_name("actual_rattle_040_main")))
u32 actual_rattle_040_main(void){
 before(0);output=stream_new(scalar(1),stream_buffer);initialized=1;
 V r=actual_main_body();ended=1;done(scalar(0));
 return (u32)r.w[0];
}
__attribute__((export_name("source_mutant_040_main")))
u32 source_mutant_040_main(void){
 before(0);output=stream_new(scalar(1),stream_buffer);initialized=1;
 V r=mutant_main_body();ended=1;done(scalar(0));
 return (u32)r.w[0];
}
'''
def arith(name,contents):
 m=re.search(r'Binary\((Add|Mul)\(Wrapping\), Int\(U32\), Copy\(0\), Copy\(1\)\)',contents)
 NEED(m and m[1]==name,'expected original 32-bit wrapping intrinsic')
 n='add' if name=='Add' else 'mul';op='+' if name=='Add' else '*'
 return f'static V original_wrap_{n}(V a,V b){{return scalar((u32)a.w[0]{op}(u32)b.w[0]);}}'
def lower_option_printer_drop(d):
 impl=d['printer-drop-impl.txt']
 opt=d['option-drop-impl.txt']
 NEED('trait_id: ItemId { hash: 13506221361873095196 }' in impl and
      'methods: [Method { function: ItemId { hash: 13036319160975291559 }' in impl,
      'wrong concrete Printer Drop slot')
 NEED('item=16478982417904768190' in opt and
      'methods: [Method { function: ItemId { hash: 7988871752271903412 }' in opt,
      'wrong concrete Option Drop target')
 # The genuine specialized Printer Drop is an actual one-statement no-op body.
 # Do not generalize this to any other object, or erase Option's branch.
 printer=d['printer-drop.txt'].splitlines()
 NEED(printer[2:]==['0:Return(Constant(Unit, 0))','total_statements=1'],'not the original trivial concrete Printer Drop')
 raw=d['option-drop.txt']
 old='Method(Known(1), ItemId { hash: 13506221361873095196 }, 0, [])'
 NEED(raw.count(old)==1,'not original Drop dispatch')
 raw=raw.replace(old,'Function(ItemId { hash: 13036319160975291559 }, [])')
 bf.CALLS[13036319160975291559]=('original_printer_drop',1)
 bf.FNS['option-drop']=(7988871752271903412,'original_option_printer_drop',1)
 # Unlike StreamLower's mutex-specific generic State, the Drop scope has
 # a pinned concrete Printer + its checked witness. No other type is admitted.
 frame=last.Lift.__new__(last.Lift)
 frame.name='option-drop';frame.cname='original_option_printer_drop';frame.argc=1
 h,t,*stm=raw.splitlines();m=re.fullmatch(r'type_terms=\[(.*)\]\ttype_parameter_count=2\tentry=Start',t)
 NEED(m,t)
 frame.rawterms=k16.split(m[1]);frame.terms=k16.terms(m[1],2)
 hdr=h.split('\t');types=k16.split(hdr[2].removeprefix('parameters=[').removesuffix(']'))+k16.split(hdr[4].removeprefix('variables=[').removesuffix(']'))
 frame.typ=[frame.ty(v) for v in types];frame.text=k16.body_map('option-drop',stm);frame.slotids=set()
 return ('static V original_printer_drop(V p0){(void)p0;return scalar(0);}\n'
         'static V original_option_printer_drop(V p0){\n'+frame.fn()+'\n}')
def lower(d,pins):
 for n,raw in d.items():NEED(sha(raw)==pins[n],n+' not original compiler body')
 z={n:v.decode() for n,v in d.items()}
 original,mutant=z['original-main.txt'],z['mutant-main.txt']
 before='Constant(Int(U32), 39)';after='Constant(Int(U32), 40)'
 NEED(original.count(before)==1 and original.replace(before,after)==mutant,'the compiled source mutation escaped its one LCG constant')
 scalar=z['original-scalar.txt'];NEED('item=18040728046047335837' in scalar and re.findall(r'^DIRECT:(\d+)',scalar,re.M)==['9782134879525959944','11887117572019382255'],'not actual L2 source scalar closure')
 out=[BASE,arith('Add',z['wrapping-add.txt']),arith('Mul',z['wrapping-mul.txt'])]
 out.append(lower_option_printer_drop(z))
 for name,(id,fn,argc) in bf.FNS.items():
  if argc!=0 or name not in ('original-main','mutant-main'):continue
  body=z[name+'.txt'];NEED(f'\titem={id}\tparameters=[]' in body.splitlines()[0],name)
  out.append(f'static V {fn}(void)'+'{\n'+Main(name,body).fn()+'\n}')
 return '\n'.join(out+[END])
def main(cap,pins_path,display_path,dest):
 pins=json.loads(Path(pins_path).read_text())
 a=Path(cap).read_bytes();g=Path(display_path).read_bytes()
 NEED(sha(a)==pins.pop('archive') and sha(g)==pins.pop('display_generated'),'wrong source-provenance input')
 with zipfile.ZipFile(cap) as z:d={n:z.read(n) for n in pins}
 c=lower(d,pins)
 for n in ('original-main.txt','wrapping-add.txt','printer-drop-impl.txt'):
  try:lower(dict(d,**{n:d[n]+b'\n'}),pins)
  except ValueError as e:NEED('not original compiler body' in str(e),str(e))
  else:raise AssertionError('dirty original input accepted')
 Path(dest).write_text(g.decode()+'\n'+c)
 print('Lowered both actual compiler mains, checked source-only mutant and concrete body identities.')
if __name__=='__main__':main(*sys.argv[1:])
