"""K4 read-only, pinned pre-layout evidence for the original array iterator.
Consumes debug dumps emitted from genuine Stage 5 MIR. Does not emit code or
infer an ABI. The versioned exporter reads just this closed type grammar.
"""
import ast, hashlib, json, re, sys, zipfile
from pathlib import Path

I1="ab19f31077b60c53d77e850166c69d6c57d112beb645b089b4431870ec5e17dd"
K3="74ba6b8883a85dc6bc7d388a1afcbd3ebb1cfad9a44334e216e3229762aa5806"
CORE="2a11021a79c5da533b63838a9ad1573e0ce08afd96eac4ac9752ef2b4ef76533"
WRAPPER="9fb0c908b1a9412a0dbb2b0a1e3464d10871888f032d8eac382d3c64f557fd81"
NEXT="3101176498261701519"
def require(x, message):
    if not x: raise ValueError(message)
def digest(b):
    return hashlib.sha256(b).hexdigest()
def read_zip(path,zh,file,fh):
    require(digest(Path(path).read_bytes())==zh,"wrong source archive")
    with zipfile.ZipFile(path) as z: b=z.read(file)
    require(digest(b)==fh,"wrong compiler projection")
    return b.decode()

def parse_list(s):
    # Turn the closed debug-print grammar into an AST, not executable code.
    s=re.sub(r'ItemId \{ hash: (\d+) \}',r'\1',s)
    return ast.parse(s,mode="eval").body

def decls(core):
    defs={}
    for row in core.splitlines():
        if not row.startswith("definition="):continue
        m=re.fullmatch(r'definition=([^\t]+)\titem=(\d+)\ttyped=Type\(TypeDefinition \{ generics: Generics \{ parameter_count: (\d+), terms: (.*?) \}, variants: (.*?), repr: Repr \{ orders: \[\], discriminants: \[\], tag: None, align: 1, valid: None \}, hides_niche: false \}\)',row)
        require(m,"unsupported type definition or repr")
        path,item,n,terms,variants=m.groups()
        require(item not in defs,"duplicate type definition")
        defs[item]=(path,int(n),parse_list(terms),parse_list(variants))
    return defs

def concrete(node,env,defs,depth=0):
    require(depth<24,"unbounded type cycle")
    sub=lambda n:concrete(n,env,defs,depth+1)
    def idx(n):
        require(isinstance(n,ast.Constant) and type(n.value)==int and 0<=n.value<len(env),"bad term reference")
        return env[n.value]
    if isinstance(node,ast.List): return [sub(n) for n in node.elts]
    if isinstance(node,ast.Name) and node.id in ("U32","Usize"):return node.id
    require(isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and not node.keywords,"unsupported term")
    name,a=node.func.id,node.args
    if name=="Term" and len(a)==1:return idx(a[0])
    if name=="Int" and len(a)==1 and sub(a[0])=="U32":return "u32"
    if name=="Type" and len(a)==1:return sub(a[0])
    if name=="Const" and len(a)==1 and isinstance(a[0],ast.Constant) and type(a[0].value)==int:return {"const":a[0].value}
    if name=="MaybeUninit" and len(a)==1:return {"maybe_uninit":sub(a[0])}
    if name=="Array" and len(a)==2:
        elem,n=idx(a[0]),idx(a[1]); require(isinstance(n,dict) and set(n)=={"const"},"array bound not constant")
        return {"array":elem,"length":n["const"]}
    if name=="Named" and len(a)==2 and isinstance(a[0],ast.Constant) and isinstance(a[1],ast.List):
        item=str(a[0].value); require(item in defs,"unknown named type")
        path,n,terms,variants=defs[item]; args=[idx(x) for x in a[1].elts]; require(len(args)==n,"generic arity")
        for x in terms.elts: args.append(concrete(x,args,defs,depth+1))
        return {"type":path,"id":item,"variants":concrete(variants,args,defs,depth+1)}
    raise ValueError("unsupported type term: "+name)

def witness(core,wrapper):
    defs=decls(core)
    # Only a direct, transparent original wrapper is admitted.
    call=re.search(r'^0:Call\(1, Function\(ItemId \{ hash: (\d+) \}, \[Known\((\d+)\), Known\((\d+)\)\]\), \[Copy\(2\)\]\)$',wrapper,re.M)
    require(call and call[1]==NEXT and wrapper.count("0:Call(")==1,"ambiguous wrapper call")
    row=re.search(r'^type_terms=(\[.*\])\ttype_parameter_count=0\tentry=Start$',wrapper,re.M)
    require(row,"non-ground wrapper"); wt=parse_list(row[1]).elts
    def ground(n):return concrete(wt[int(n)],[],defs)
    params=[ground(call[2]),ground(call[3])]
    require(params==["u32",{"const":7}],"unvalidated specialization")
    m=re.search(r'^entry=core::array::iter::impl-Iterator-for-IntoIter-T-N::next\titem='+NEXT+r'\t[^\n]+\ntype_terms=(\[[^\n]+\])\ttype_parameter_count=2\tentry=Start\n([\s\S]*?)^total_statements=24$',core,re.M)
    require(m,"original generic function missing"); env=params.copy()
    for t in parse_list(m[1]).elts: env.append(concrete(t,env,defs))
    body=m[2]; effects=[]
    for line in body.splitlines():
        p=re.search(r'(Load|Store|AddressOf)\(Place \{ pointer: Copy\(0\), ty: Term\((\d+)\), projections: \[([^\]]*)\] \}',line)
        if not p:continue
        value=env[int(p[2])]; path=[]
        for e in re.split(r', (?=(?:Field|Element)\()',p[3]):
            field=re.fullmatch(r'Field\((\d+), (\d+)\)',e); elem=re.fullmatch(r'Element\(Copy\((\d+)\)\)',e)
            if field:
                vi,fo=map(int,field.groups()); value=value["variants"][vi][fo];path.append({"variant":vi,"field":fo})
            elif elem:
                require(isinstance(value,dict) and "array" in value,"index into non-array");value=value["array"];path.append({"index_local":int(elem[1])})
            else:raise ValueError("unknown projection")
        effects.append({"operation":p[1],"logical_path":path,"value":value})
    require([e["operation"] for e in effects]==["Load","Load","Store","AddressOf"],"unexpected root use set")
    require([e["value"] for e in effects[:3]]==["Usize"]*3 and effects[0]["logical_path"]==effects[2]["logical_path"] and effects[0]["logical_path"]!=effects[1]["logical_path"],"unexpected bound fields")
    require(effects[-1]["value"]["variants"]==[[{"maybe_uninit":"u32"}]] and effects[-1]["value"]["id"]=="13522817929328472137","not an original concrete Slot")
    require(env[2]["variants"]==[[],["u32"]],"expected concrete Option")
    require(re.findall(r'^DIRECT:(\d+)$',body,re.M)==["8072197529895318436"],"expected the actual move primitive")
    return {"format":"rattle-prelayout-evidence/v1","stage5_compiler_sha256":"f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0","core_dump_sha256":CORE,"wrapper_dump_sha256":WRAPPER,"evidence":"read-only extraction from published typed MIR projections before native specialization; not a hook inside the specializer","original_item":NEXT,"generic_arguments":params,"iterator":env[3],"result":env[2],"root_memory_uses":effects,"take_whole_item":"8072197529895318436","proof_context":"source-contract references only; not a proof of a target implementation","byte_offsets":None,"target_abi":None,"ownership_execution":"not verified on non-x86"}
def main():
    core=read_zip(sys.argv[1],I1,"core-family.mir.txt",CORE)
    wrapper=read_zip(sys.argv[2],K3,"transition.mir.txt",WRAPPER)
    result=witness(core,wrapper)
    negatives=[(core,wrapper.replace("Const(7)","Const(8)")),(core,wrapper.replace(NEXT,"1")),(core.replace("Array(2, 1)] }, variants: [[Usize, Usize, Term(3)]]","Array(2, 1)] }, variants: [[Usize, Int(U32), Term(3)]]"),wrapper),(core.replace("DIRECT:8072197529895318436","DIRECT:1"),wrapper)]
    for a,b in negatives:
        require((a,b)!=(core,wrapper),"ineffective mutation")
        try:witness(a,b)
        except (ValueError,IndexError,KeyError,TypeError):pass
        else:raise RuntimeError("mutation accepted")
    result["semantic_rejection_controls"]=len(negatives)
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
