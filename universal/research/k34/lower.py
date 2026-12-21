"""Original K31+K32+K33 bounded borrow lowering. Private experimental model, not production ABI."""
import base64,hashlib,json,io,pathlib,sys,zipfile
R=pathlib.Path(__file__).resolve().parent
def req(ok,why):
 if not ok: raise ValueError(why)
def read(path,h):
 data=base64.b64decode(path.read_bytes());req(hashlib.sha256(data).hexdigest()==h,path.name)
 z=zipfile.ZipFile(io.BytesIO(data));req(z.testzip() is None,'transport corrupt');return z

def inputs():
 q=read(R.parent/'archive/k31/moment-receipt.zip.b64','c78f6a31a163bea292e6c1d7c3c4a5da861ee7d054457096e525af4519558999')
 z=read(R.parent/'archive/k33/packed-inventory.zip.b64','ce0d5810c04d5fa05a5e8132fb9854d2507402d25463f176639559c171729ef3')
 k=read(R/'geometry.zip.b64','96f0f6e679d5cfaaafe083896a087ca6bb571aac2f499209b5ff0cd3e8c11784')
 receipt=k.read('positive.antt').decode();claims=k.read('result.tsv').decode().splitlines()
 req({'positive_equalities\t24','rejected_field\t1','rejected_pointer\t1','rejected_tag\t1'}<=set(claims),'formal geometry not checked')
 def theorem(name,query,expected):
  req(f'pub wasm_{name} : {query} ≡ {expected}\nwasm_{name} = refl' in receipt,name)
 for n,f,v in [('option_size','sz wasm_geometry option_ty',2),('option_align','al wasm_geometry option_ty',1),('tag_offset','tag_start wasm_geometry',0),('tag_width','tag_size wasm_geometry',1),('none_tag','tag_num wasm_geometry 0','some 0'),('some_tag','tag_num wasm_geometry 1','some 1'),('some_field','field_at wasm_geometry 1 0','some 1'),('ptr_size','sz wasm_geometry ptr_ty',4),('ptr_align','al wasm_geometry ptr_ty',4)]: theorem(n,f,v)
 source=[json.loads(l) for l in q.read('original.jsonl').splitlines()]
 def one(k):
  a=[x for x in source if x['kind']==k];req(len(a)==1,k);return a[0]
 a=one('source-formal'); link=one('same-admission')
 req((a['id'],a['mode'],a['referent'],a['argument'],a['result'])==('15483147634422997013','unique','17723169604853152851','u8','unit'),'source formal')
 req((link['caller'],link['loan_point'],link['point'],link['argument'],link['destination'],link['same_compiler_body'],link['official_solution'])==('1549270813374433682',4,5,3,4,True,True),'source admission')
 m=[x for x in source if x['kind']=='loan-moment'];req(len(m)==27 and {(x['p'],x['phase']) for x in m}=={(p,t) for p in range(9) for t in range(3)},'moment completeness')
 for x in m: req(x['hidden'] is False and x['given'] is False and x['live_holders']==int((x['p'],x['phase']) in {(4,2),(5,0),(5,1)}),'scope/loan')
 meta=json.loads(z.read('summary.json'));req(hashlib.sha256(q.read('variants.mir')).hexdigest()==meta['inputs']['variants'],'packed source')
 req('option_ty = instance_of '+a['referent']+' (to_args [ scalar (int u8) ])' in receipt,'formal type identity')
 return z,{k:hashlib.sha256(z.read('variants-'+k+'.jsonl')).hexdigest() for k in ('lent','change')}

def compile_case(z,allowed,prefix='variants'):
 defs={}
 for name in ('change','lent'):
  packet=z.read(prefix+'-'+name+'.jsonl');req(hashlib.sha256(packet).hexdigest()==allowed[name],'not the original bound packed function: '+name)
  rows=[json.loads(r) for r in packet.splitlines()];h=rows[0]
  req(h['name']=='variants::'+name and h['target_authorized'] is False,'not a source inventory')
  req(h['item']=={'lent':'1549270813374433682','change':'15483147634422997013'}[name],'nominal function identity')
  req([x['term'] for x in rows if 'term' in x]==[{'type':'u8'},{'named':'17723169604853152851','args':[0]}],'concrete term')
  locals_=[x['local'] for x in rows if 'local' in x]
  req(len(locals_)==h['variables'],'variable shape')
  def local(i):
   req(type(i) is int and 0<=i<=len(locals_),'IR local');return '$l'+str(i)
  def term(x): return x=={'term':1}
  def operand(o):
   if set(o)=={'copy'}: return f'local.get {local(o["copy"])}'
   req(set(o)=={'const'},'unknown operand');c=o['const']
   req((c['type']=='unit' and c['bits']==0) or (c['type']=='u8' and type(c['bits']) is int and 0<=c['bits']<=255),'constant range')
   return f'i32.const {c["bits"]}'
  def place(p):
   req(p['project']==[] and term(p['type']),'scoped indirect place')
   return f'local.get {local(p["local"])}'
  def value(v):
   op=v['op']
   if op=='address_of': return place(v['place'])
   if op=='load': return place(v['place'])+' call $load_option'
   if op=='construct':
    req(term(v['type']) and v['variant']==1 and len(v['args'])==1,'variant')
    return operand(v['args'][0])+' i32.const 1 i32.add'
   raise ValueError('unsupported rvalue '+op)
  c=[];scopes=[]
  for row in (r for r in rows if 'op' in r):
   op=row['op']
   if op=='storage':
    req(name=='lent' and not scopes and term(row['type']) and row['dst']==1,'private cell')
    scopes.append(row['dst']);c+=['i32.const 64 local.set '+local(row['dst'])]
   elif op=='end_storage':
    req(scopes==[1],'storage ending');scopes.pop()
   elif op=='store': c+=[place(row['place'])+' '+operand(row['value'])+' call $store_option']
   elif op=='assign': c+=[value(row['value'])+' local.set '+local(row['dst'])]
   elif op=='direct_call':
    req(name=='lent' and scopes==[1] and row['callee']=='15483147634422997013' and row['generic_args']==[] and row['args']==[{'copy':3}],'original call')
    c+=[operand(row['args'][0])+' call $change local.set '+local(row['dst'])]
   elif op=='return': c+=[operand(row['value'])+' return']
   else: raise ValueError('unsupported statement '+op)
  req(not scopes,'unterminated cell')
  decl=' '.join('(local '+local(i)+' i32)' for i in range(1,len(locals_)+1))
  defs[name]='(func $'+name+' (param $l0 i32) (result i32) '+decl+'\n  '+'\n  '.join(c)+'\n  unreachable)'
 # API represents None as 0, Some(u8) as 1..256. It does not expose the address or
 # a by-value ABI to a different compiler. An inaccessible, single private cell fits
 # here because there are no imports, shared memory, self-calls, or reentrant paths.
 return '''(module
 (memory 1 1)
 (func $store_option (param $a i32) (param $v i32)
  local.get $a local.get $v i32.eqz i32.eqz i32.store8
  local.get $v if local.get $a local.get $v i32.const 1 i32.sub i32.store8 offset=1 end)
 (func $load_option (param $a i32) (result i32)
  local.get $a i32.load8_u if (result i32) local.get $a i32.load8_u offset=1 i32.const 1 i32.add else i32.const 0 end)
 '''+defs['change']+'\n '+defs['lent']+'''
 (func $adapter (export "lent") (param $val i32) (result i32)
  local.get $val i32.const 256 i32.gt_u if unreachable end
  local.get $val call $lent))\n'''
if __name__=='__main__':
 z,allowed=inputs()
 base=compile_case(z,allowed)
 for other in ['mismatch-caller','mismatch-callee']:
  try: compile_case(z,allowed,other)
  except ValueError as e: req('not the original bound packed function' in str(e),str(e))
  else: raise RuntimeError('unbound variant admitted')
 pathlib.Path(sys.argv[1]).write_text(base)
