"""Extend K5's actual source declarations with Option layout and encode/decode assertions."""
import csv, hashlib, pathlib
root=pathlib.Path(__file__).resolve().parent.parent
base=(root/'k5/evidence/positive.antt').read_bytes()
samples=(root/'k4/evidence/samples.csv').read_bytes()
assert hashlib.sha256(base).hexdigest()=='9e7b831ed67253659af53e7794408d5deb0d0fbb4f58a044d07e300c9b3c0a30'
assert hashlib.sha256(samples).hexdigest()=='c4bdab702fcea4b2d66be47547da5ab3c0a01c6d626f415f7972f43aee9e0b5d'
rows=list(csv.DictReader(samples.decode().splitlines()))
assert len(rows)==256
print('''from RattleLanguage.Bytes use Bytes, from_list, to_list
from RattleLanguage.Layout.Shapes use tag_of_variant, variant_of_tag
from RattleLanguage.Value use Byte, Value, aggregate, byte, uninit, no_provenance, next_value, no_values
from std.List use List''')
print(base.decode().split('pub wasm_slot_size :')[0])
print('''abbrev tag_off : Target → ℕ
tag_off t = elim (shape_of (program t) option_ty) [ none ↦ 9999 | some s ↦ s.tag.start ]
abbrev tag_width : Target → ℕ
tag_width t = elim (shape_of (program t) option_ty) [ none ↦ 9999 | some s ↦ s.tag.size ]
abbrev payload_offset : Target → ℕ
payload_offset t = elim (shape_of (program t) option_ty) [
  | none ↦ 9999
  | some s ↦ elim (get_elem? s.variants 1) [
    | none ↦ 9999
    | some v ↦ elim (get_elem? v 0) [ none ↦ 9999 | some f ↦ f.offset ]
  ]
]
abbrev tag : Target → ℕ → Option ℕ
tag t v = elim (shape_of (program t) option_ty) [ none ↦ none | some s ↦ tag_of_variant s v ]
abbrev variant : Target → ℕ → Option ℕ
variant t x = elim (shape_of (program t) option_ty) [ none ↦ none | some s ↦ variant_of_tag s x ]
abbrev b : ℕ → Byte
b x = byte x no_provenance
abbrev decode : Target → Bytes → Option Value
decode t raw = elim (layout_of (program t) option_ty) [ none ↦ none | some l ↦ l.decode raw ]
abbrev encoded : Target → Value → List Byte
encoded t val = elim (layout_of (program t) option_ty) [
  | none ↦ []
  | some l ↦ elim (l.encode 0 val) [ none ↦ [] | some bytes ↦ to_list 8 bytes ]
]
abbrev some_for : Target → Bytes → Option Value
some_for t raw = elim (layout_of (program t) elem) [
  | none ↦ none | some l ↦ elim (l.decode raw) [
    | none ↦ none | some v ↦ some (aggregate option_ty 1 (next_value v no_values))
  ]
]
abbrev encode_optional : Target → Option Value → List Byte
encode_optional t none = []
encode_optional t (some v) = encoded t v
''')
def assertion(name,l,r):print('pub '+name+' : '+l+' ≡ '+r+'\n'+name+' = refl\n')
def ll(arr):return '[ '+', '.join('uninit' if x is None else '(b '+str(x)+')' for x in arr)+' ]'
for t,ns in [('wasm_geometry','wasm'),('x86_64','native')]:
    a=lambda n,l,r:assertion(ns+'_'+n,l,r)
    for name,l,r in [('size','sz '+t+' option_ty','8'),('alignment','al '+t+' option_ty','4'),('tag_offset','tag_off '+t,'0'),('tag_width','tag_width '+t,'4'),('payload','payload_offset '+t,'4'),('none_tag','tag '+t+' 0','some 0'),('some_tag','tag '+t+' 1','some 1'),('invalid_256','variant '+t+' 256','none'),('invalid_257','variant '+t+' 257','none')]:a(name,l,r)
    a('actual_none_padding','encoded '+t+' (aggregate option_ty 0 no_values)',ll([0]*4+[None]*4))
    a('none_ignores_payload','decode '+t+' (from_list '+ll([0]*4+[219,8,145,254])+')','some (aggregate option_ty 0 no_values)')
    a('rejects_wide_fake_some','decode '+t+' (from_list '+ll([1,1,0,0,219,8,145,254])+')','none')
    for i in [0,127,255]:
        word=int(rows[i]['actual']); raw=list(word.to_bytes(4,'little'))
        expected='some_for '+t+' (from_list '+ll(raw)+')'
        packed=ll([1,0,0,0]+raw)
        a('dec_sample_'+str(i),'decode '+t+' (from_list '+packed+')',expected)
        a('enc_sample_'+str(i),'encode_optional '+t+' ('+expected+')',packed)
