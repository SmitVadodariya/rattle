"""Emit a closed AnTT query from authentic Stage 5 typed definitions.
No target byte offsets are supplied to the upstream layout algorithm.
"""
import ast, importlib.util, pathlib, sys
P=pathlib.Path(__file__).resolve().parent.parent/"k4"/"prelayout.py"
spec=importlib.util.spec_from_file_location("prelayout",P)
k4=importlib.util.module_from_spec(spec);spec.loader.exec_module(k4)
core=k4.read_zip(sys.argv[1],k4.I1,"core-family.mir.txt",k4.CORE)
wrapper=k4.read_zip(sys.argv[2],k4.K3,"transition.mir.txt",k4.WRAPPER)
obs=k4.witness(core,wrapper);defs=k4.decls(core)
known={"slot":"13522817929328472137","window":"1930693577956185761","iterator":"16244485790740137073","option":"17723169604853152851"}
def ls(x):return "[]" if not x else "[ "+", ".join(x)+" ]"
def num(n):
    assert isinstance(n,ast.Constant) and type(n.value)==int and n.value>=0
    return str(n.value)
def ty(n):
    if isinstance(n,ast.Name) and n.id=="Usize":return "usize"
    if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):
        if n.func.id=="Term":return "(generic "+num(n.args[0])+")"
        if n.func.id=="MaybeUninit":return "(maybe_uninit "+ty(n.args[0])+")"
    raise ValueError(ast.dump(n))
def term(n):
    if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):
        a=n.args
        if n.func.id=="Named":
            assert isinstance(a[1],ast.List)
            return "(named_term "+num(a[0])+" "+ls([num(i) for i in a[1].elts])+")"
        if n.func.id=="Array":return "(array_term "+num(a[0])+" "+num(a[1])+")"
    return "(type_term "+ty(n)+")"
requires="""from Prim.Native.Nat use ℕ
from native.Bool use eqb
from native.List use get_elem?
from RattleLanguage.Syntax use TypeDefinition, TypeId, default_repr, generic, usize, int, u32, maybe_uninit, named_term, array_term, type_term
from RattleLanguage.Layout use layout_of, shape_of
from RattleLanguage.Target use Target, bits32, little_endian, x86_64
from RattleLanguage.Types use Concrete, Declarations, a_const, array_of, scalar, instance_of, to_args
from std.Bool use true, false, cond
from std.List use [], ◌∷◌
from std.Option use Option, none, some
from std.Path use refl, ◌≡◌
"""
out=[requires]
for var,item in known.items():
    _,argc,terms,variants=defs[item]
    out+=["abbrev "+var+"_def : TypeDefinition",var+"_def = record { generics = record { parameter_count = "+str(argc)+"; terms = "+ls([term(x) for x in terms.elts])+" }; variants = "+ls([ls([ty(x) for x in v.elts]) for v in variants.elts])+"; repr = default_repr; hides_niche = false }",""]
select="none"
for var,item in reversed(list(known.items())):select="(cond (eqb id "+item+") (some "+var+"_def) "+select+")"
out+=["abbrev selected : TypeId → Option TypeDefinition","selected id = "+select,""]
out+=["""abbrev wasm_geometry : Target
wasm_geometry = record {
  pointer_size = bits32; pointer_align = 4; int_max_align = 16;
  are_powers = (2, 4, refl, refl); endianness = little_endian;
  max_atomic_size = 4; has_fetch = λ _ _. false; page_size = 65536;
  has_system_calls = false; has_mapping = false; has_threads = false; has_thread_locals = false;
}
abbrev program : Target → Declarations
program t = record { target = t; limits = record { max_type_depth = 16 }; types = selected;
  impls = λ _. none; any_trait = 0; thread_locals = λ _. none }
abbrev sz : Target → Concrete → ℕ
sz t c = elim (layout_of (program t) c) [ none ↦ 9999 | some l ↦ l.size ]
abbrev al : Target → Concrete → ℕ
al t c = elim (layout_of (program t) c) [ none ↦ 9999 | some l ↦ l.align ]
abbrev off : Target → Concrete → ℕ → ℕ
off t c i = elim (shape_of (program t) c) [
  | none ↦ 9999
  | some s ↦ elim (get_elem? s.variants 0) [
    | none ↦ 9999
    | some v ↦ elim (get_elem? v i) [ none ↦ 9999 | some field ↦ field.offset ]
  ]
]
abbrev elem : Concrete
elem = scalar (int u32)
"""]
for var,item in known.items():
    arg=["elem"] if var in ("slot","option") else ["elem","a_const 7"]
    out+=["abbrev "+var+"_ty : Concrete",var+"_ty = instance_of "+item+" (to_args "+ls(arg)+")",""]
out+=["abbrev slots_ty : Concrete","slots_ty = array_of slot_ty 7",""]
for prefix,target,vals in [("wasm","wasm_geometry",[36,4,4,8]),("native","x86_64",[48,8,8,16])]:
    extent,align,end,items=vals
    cases=[("slot_size","sz", "slot_ty",4),("slot_alignment","al","slot_ty",4),("slot_inner","off","slot_ty 0",0),
           ("slots_size","sz","slots_ty",28),("slots_alignment","al","slots_ty",4),
           ("window_size","sz","window_ty",extent),("window_align","al","window_ty",align),
           ("start_offset","off","window_ty 0",0),("end_offset","off","window_ty 1",end),("items_offset","off","window_ty 2",items),
           ("iterator_size","sz","iterator_ty",extent),("iterator_align","al","iterator_ty",align),("window_offset","off","iterator_ty 0",0)]
    for label,op,args,n in cases:
        name=prefix+"_"+label
        out += ["pub "+name+" : "+op+" "+target+" "+args+" ≡ "+str(n),name+" = refl",""]
print("\n".join(out))
