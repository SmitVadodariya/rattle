"""Read bounded Drop dispatch from genuine captured client and Core MIR.
No code emission and no inference about arbitrary T or target machine ABI.
"""
from pathlib import Path
import ast, hashlib, json, re, sys, zipfile
H="be3f1e13de64da99435001d611ace291491661e81730e4b12b647ec5a0442abe"
D="13506221361873095196"; U="3713296701635248778"; S="18245947947399123029"
A="2624955436387288035"; W="11213330642723425856"; I="1587781380744789540"
def ck(x,msg):
    if not x:raise ValueError(msg)
def selected(src,arg=()):
    rhs=re.search(r'^type_terms=(\[[^\n]*\])\ttype_parameter_count=(\d+)',src,re.M)
    ck(rhs and int(rhs[2])==len(arg),"wrong generic environment")
    nodes=ast.parse(re.sub(r'ItemId \{ hash: (\d+) \}',r'\1',rhs[1]),mode="eval").body.elts
    env=list(arg)
    for n in nodes:
        op=n.func.id;a=n.args
        if op in ("Named","Impl"):
            val=(op,str(a[0].value),tuple(env[i.value] for i in a[1].elts))
        elif op=="Const":val=("Const",a[0].value)
        elif op=="Type":val=("Type",ast.unparse(a[0]))
        elif op=="Array":val=("Array",env[a[0].value],env[a[1].value])
        else:raise ValueError("unhandled table term "+op)
        env.append(val)
    return env
def args_of(body,id,env):
    m=re.findall(r':Call\(\d+, Function\(ItemId \{ hash: '+id+r' \}, \[([^\]]*)\]\),',body)
    ck(len(m)==1,"ambiguous call input: "+id)
    return tuple(env[int(i)] for i in re.findall(r'Known\((\d+)\)',m[0]))
def resolve(core,check,main):
    tables={}; functions={}
    for line in core.splitlines():
        q=re.fullmatch(r'definition=([^\t]+)\titem=(\d+)\ttyped=Impl\(Impl \{ trait_id: ItemId \{ hash: (\d+) \}.*methods: \[(.*)\] \}\)',line)
        if q:
            ck(q[3]==D and q[2] not in tables,"wrong or duplicate Drop table")
            tables[q[2]]=[(g[0],list(map(int,re.findall(r'\d+',g[1])))) for g in re.findall(r'Method \{ function: ItemId \{ hash: (\d+) \}, arguments: \[([^\]]*)\] \}',q[4])]
            ck(len(tables[q[2]])==2,"wrong Drop arity")
    for m in re.finditer(r'^entry=[^\t]+\titem=(\d+)\t[\s\S]*?^total_statements=(\d+)$',core,re.M):functions[m[1]]=m[0]
    def method(w,k):
        ck(w[0]=="Impl" and w[1] in tables,"not a resolved Drop witness")
        return tables[w[1]][k][0]
    main_args=args_of(main,"7281988228242725011",selected(main));u,uw=main_args
    ck(u==("Type","Int(U32)") and uw==("Impl",U,(u,)),"client does not use the concrete u32 witness")
    ty,iw=args_of(check,"4268561650924189633",selected(check))
    ck(ty==("Named","16244485790740137073",(u,("Const",7))) and iw==("Impl",I,(u,("Const",7),uw)),"wrong concrete iterator Drop binding")
    drop=method(iw,0);ck(drop=="8449337010140951690","wrong iterator Drop")
    ie=selected(functions[drop],iw[2]); slot= ("Named","13522817929328472137",(u,))
    clear=args_of(functions[drop],"17078354789434516078",ie)
    ck(clear==(u,uw),"wrong value Drop supplied to clear")
    wargs=args_of(functions[drop],"17924270456139803606",ie)
    ck(wargs==(u,("Const",7),uw),"wrong Window args")
    we=selected(functions["17924270456139803606"],wargs)
    a=args_of(functions["17924270456139803606"],"8293809470383543647",we)
    ck(a==(slot,("Const",7),("Impl",S,(u,))),"array Drop is not using actual slot witness")
    ck(tables[A][0]==("8293809470383543647",[0,1,2]),"wrong array drop slot")
    ck(method(("Impl",W,wargs),0)=="17924270456139803606","wrong Window method")
    def returns_true(fid):
        lines=[l for l in functions[fid].splitlines() if re.match(r"^\d+:",l)]
        return lines==['0:Assign(0, Operand(Constant(Bool, 1)))','0:Return(Copy(0))']
    utest=method(uw,1);stest=method(a[2],1)
    ck(utest=="15874053545103134875" and stest=="4249293567927217184" and returns_true(utest) and returns_true(stest),"concrete drops_nothing not actually true")
    ck(method(a[2],0)=="3784870066559188089" and method(uw,0)=="3937903059159534672","drop slot mismatch")
    ck("Method(Known(2), ItemId { hash: "+D+" }, 1, [])" in functions["8293809470383543647"] and "0:Then\n1:Return(Constant(Unit, 0))" in functions["8293809470383543647"],"array fast-return branch changed")
    ck("Method(Known(1), ItemId { hash: "+D+" }, 1, [])" in functions["7281988228242725011"] and "Unary(Not, Bool" in functions["7281988228242725011"],"needs_drop logic changed")
    return {"trait":D,"client_u32_witness":uw,"client_iterator_witness":iw,"array_glue_args":a,"u32_drop":method(uw,0),"u32_drops_nothing":utest,"slot_drop":method(a[2],0),"slot_drops_nothing":stest,"concrete_drops_nothing":[True,True],"scope":"source method binding at the literal u32,7; not generated non-x86 code or a theorem for arbitrary T"}
def main():
    p=Path(sys.argv[1]); ck(hashlib.sha256(p.read_bytes()).hexdigest()==H,"wrong original artifact")
    with zipfile.ZipFile(p) as z:core,check,main=(z.read(f).decode() for f in ("core.mir.txt","check.mir.txt","main.mir.txt"))
    d=resolve(core,check,main)
    bad=[(core,check,main.replace("Impl(ItemId { hash: "+U+" }, [7])","Impl(ItemId { hash: "+S+" }, [7])")),
         (core.replace("function: ItemId { hash: 4249293567927217184 }","function: ItemId { hash: 15874053545103134875 }"),check,main),
         (core.replace("0:Assign(0, Operand(Constant(Bool, 1)))","0:Assign(0, Operand(Constant(Bool, 0)))"),check,main),
         (core,check.replace("Known(3), Known(27)","Known(3), Known(26)"),main)]
    for x in bad:
        ck(x!=(core,check,main),"ineffective control")
        try:resolve(*x)
        except (ValueError,KeyError,IndexError):pass
        else:raise ValueError("changed binding admitted")
    d["rejected_mutations"]=len(bad);print(json.dumps(d,indent=2))
if __name__=="__main__":main()
