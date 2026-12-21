"""Bind K30's actual formal to the K5 declaration and instantiate original Layout semantics."""
import json, base64, hashlib, pathlib, io, zipfile, sys
expected="4e20700066a8385e01553ee04f9a2d9e4eb27b7dab2679812ade6e7eeb92f811"
def require(c,msg):
    if not c: raise ValueError(msg)
r=pathlib.Path("universal/research")
full=pathlib.Path(sys.argv[1]).read_text()
require(full==(r/'k5/evidence/positive.antt').read_text(),'K5 generated artifact differs from recorded one')
artifact=base64.b64decode((r/'k30/evidence/same-emission.zip.b64').read_bytes())
require(hashlib.sha256(artifact).hexdigest()==expected,'wrong source receipt')
z=zipfile.ZipFile(io.BytesIO(artifact))
require(hashlib.sha256(z.read('original-variants.rt')).hexdigest()=='933b9d6e37d0a22f54e34a9a0d6b4802faea5e14d924bfe899b6d4bc1ea9b3ee','not the original variants')
rows=[json.loads(s) for s in z.read('original.jsonl').splitlines()]
def record(k):
    v=[x for x in rows if x['kind']==k]; require(len(v)==1,k); return v[0]
formal=record('source-formal'); n=record('official-layout')
require(formal['mode']=='unique' and formal['argument']=='u8' and formal['result']=='unit' and formal['referent']==n['referent']=='17723169604853152851','K30 formal type identity')
require(n['authority']=='rattle-x86_64-linux','native authority missing')
selected=full.split('abbrev off :')[0]
require('eqb id '+formal['referent']+') (some option_def)' in selected,'nominal declaration not in K5')
require('int, u32,' in selected,'syntax import shape')
selected=selected.replace('int, u32,','int, u8, non_null, u32,')
print(selected.replace('from RattleLanguage.Layout use', 'from RattleLanguage.Options use ◌>>=◌\nfrom RattleLanguage.Layout use'.replace(chr(10), chr(10))))
print('abbrev option_ty : Concrete\noption_ty = instance_of '+formal['referent']+' (to_args [ scalar (int u8) ])\n')
print('''abbrev field_at : Target → ℕ → ℕ → Option ℕ
field_at t variant i = do
  s ← shape_of (program t) option_ty
  v ← get_elem? s.variants variant
  f ← get_elem? v i
  some f.offset
abbrev tag_num : Target → ℕ → Option ℕ
tag_num t i = do
  s ← shape_of (program t) option_ty
  v ← get_elem? s.tags i
  v
abbrev tag_start : Target → ℕ
tag_start t = elim (shape_of (program t) option_ty) [ none ↦ 9999 | some s ↦ s.tag.start ]
abbrev tag_size : Target → ℕ
tag_size t = elim (shape_of (program t) option_ty) [ none ↦ 9999 | some s ↦ s.tag.size ]
abbrev ptr_ty : Concrete
ptr_ty = scalar non_null''')
for p,t in [('native','x86_64'),('wasm','wasm_geometry')]:
    # x64 assertions use its independently captured Stage5 layout; Wasm has its own explicit model.
    a=n if p=='native' else dict(size=2,align=1,tag_at=0,tag_bytes=1,none=0,some=1,some_field_at=1,pointer_size=4,pointer_align=4)
    for name,query,conclusion in [
        ('option_size',f'sz {t} option_ty',a['size']),('option_align',f'al {t} option_ty',a['align']),
        ('tag_offset',f'tag_start {t}',a['tag_at']),('tag_width',f'tag_size {t}',a['tag_bytes']),
        ('none_tag',f'tag_num {t} 0','some '+str(a['none'])),('some_tag',f'tag_num {t} 1','some '+str(a['some'])),
        ('no_third_tag',f'tag_num {t} 2','none'),('empty_none',f'field_at {t} 0 0','none'),
        ('some_field',f'field_at {t} 1 0','some '+str(a['some_field_at'])),('no_second_field',f'field_at {t} 1 1','none'),
        ('ptr_size',f'sz {t} ptr_ty',a['pointer_size']),('ptr_align',f'al {t} ptr_ty',a['pointer_align'])]:
        print(f'\npub {p}_{name} : {query} ≡ {conclusion}\n{p}_{name} = refl')
