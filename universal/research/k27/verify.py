"""Build a reviewable manifest from actual immutable receipts, then test strict admission."""
from copy import deepcopy
from collections import Counter
from pathlib import Path
import json
import sys
import wire_v3 as w

CASES={
 'frugal-original':('frugal::main',{'frugal::main':'frugal-original-main.jsonl','frugal::half':'frugal-original-half.jsonl'},
                    ['frugal-original.mir','frugal-original.rt'],42),
 'frugal-mutant':('frugal::main',{'frugal::main':'frugal-mutant-main.jsonl','frugal::half':'frugal-mutant-half.jsonl'},
                  ['frugal-mutant.mir','frugal-mutant.rt'],40),
 'levels':('level_app::main',{},
           ['levels-app.mir','levels-inherits.mir','levels-app.rt','levels-inherits.rt'],7),
}
CASES['levels'][1].update({'level_app::main':'levels-main.jsonl',
  **{'inherits::'+s:'levels-'+s+'.jsonl' for s in ('seven','keep','same')}})


def load_receipt(root,case):
    main,names,extras,expected=CASES[case]
    payload={f:(root/f).read_bytes() for f in [*names.values(),*extras,
                    case+'-native.status',case+'-interpreter.status','export-v3.rt']}
    for kind in ('native','interpreter'):
        for channel in ('stdout','stderr'):
            assert (root/f'{case}-{kind}.{channel}').read_bytes()==b''
    assert payload[case+'-native.status']==f'{expected}\n'.encode()
    assert payload[case+'-interpreter.status']==f'returned {expected}\n'.encode()
    return main,names,payload


def derive(root):
    compiler=(root/'compiler.sha256').read_text().strip()
    archive=(root/'compiler-archive.sha256').read_text().strip()
    assert compiler==w.v1.COMPILER and archive==w.v1.COMPILER_ARCHIVE
    assert (root/'borrowed.rejection').read_text()=='v3 cannot infer borrow ownership\n'
    assert (root/'rv64.rejection').read_text()=='unrecognized v3 target\n'
    assert (root/'borrowed.part').read_bytes()==(root/'rv64.part').read_bytes()==b''
    reg={'schema':w.SCHEMA,'version':3,'target':w.TARGET[0],'pointer_bits':32,'byte_order':'little',
         'upstream':w.v1.COMMIT,'compiler_sha256':compiler,'compiler_archive_sha256':archive,
         'exporter_binary_sha256':w.pin((root/'exporter.sha256').read_text().strip()),
         'exporter_source_sha256':w.sha((root/'export-v3.rt').read_bytes()),'cases':{}}
    for c in CASES:
        main,names,parts=load_receipt(root,c)
        closure,_=w.packet_graph({k:parts[v] for k,v in names.items()},main)
        reg['cases'][c]={'artifacts':{k:w.sha(d) for k,d in parts.items()},'closure':closure}
    return reg


def patch(data,callback):
    rows=[w.j(s) for s in data.decode('ascii').splitlines()]
    callback(rows)
    return (''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows)).encode()


def must_refuse(fn,includes):
    try:fn()
    except w.Refused as e:
        assert includes in str(e),(includes,str(e))
    else: raise AssertionError('admitted '+includes)


def run(root,out,reg):
    assert derive(root)==reg,'compiler or case provenance mismatch'
    target_roots=[]
    for c in CASES:
        main,names,parts=load_receipt(root,c)
        met,src=w.admit(reg,c,parts,main,names)
        target_roots.append((c,met))
        for uid,s in src.items():(out/f'{c}-{uid}.c').write_text(s)
    (out/'closures.json').write_text(json.dumps(dict(target_roots),indent=2)+'\n')
    mo=dict(target_roots)
    assert mo['frugal-original']==mo['frugal-mutant'],'argument mutation should not change call identity/signature'
    orig_main=(root/CASES['frugal-original'][1]['frugal::main']).read_bytes()
    mut_main=(root/CASES['frugal-mutant'][1]['frugal::main']).read_bytes()
    assert orig_main!=mut_main
    assert (root/'frugal-original-half.jsonl').read_bytes()==(root/'frugal-mutant-half.jsonl').read_bytes()
    shape=mo['levels'];rels=Counter((a['symbol'],e['callee']) for a in shape['functions'] for e in a['calls'])
    assert len(shape['functions'])==4 and sum(rels.values())==4
    assert any(r>0 and k[0]=='inherits::keep' for k,r in rels.items()),'real transitive callee absent'
    c='frugal-original'
    rootfn,names,payload=load_receipt(root,c)
    names_only={k:payload[v] for k,v in names.items()}
    main_fn='frugal::main'; leaf='frugal::half'
    def first(rows,tag):return next(q for q in rows if q.get('op')==tag)
    def reject_packet(name,change,why):
        samples={**names_only,name:patch(names_only[name],change)}
        must_refuse(lambda:w.packet_graph(samples,rootfn),why)
    tests=[
      (leaf,lambda x:x[0].update(version=2),'unrecognized copy-call packet'),
      (leaf,lambda x:x[0].update(pointer_bits=64),'wrong target'),
      (leaf,lambda x:x[1].update(mode='borrow_mut'),'unsupported formal ownership mode'),
      (leaf,lambda x:x[1].update(parameter='nonnull'),'borrow/pointer'),
      (leaf,lambda x:x[1].update(parameter='uword'),'borrow/pointer'),
      (leaf,lambda x:x[0].update(result='raw_pointer'),'borrow/pointer'),
      (leaf,lambda x:x.pop(),'unexpected/missing record keys'),
      (main_fn,lambda x:first(x,'direct_call').update(args=[]),'callee arity/type mismatch'),
      (main_fn,lambda x:first(x,'direct_call').update(args=[{'const':{'type':'u32','bits':'84'}}]),'callee arity/type mismatch'),
      (main_fn,lambda x:first(x,'direct_call').update(args=[{'const':{'type':'u8','bits':'256'}}]),'value outside scalar width'),
      (main_fn,lambda x:first(x,'direct_call').update(args=[{'copy':first(x,'direct_call')['dst']}]),'copy before dominating initialization'),
      (main_fn,lambda x:first(x,'direct_call').update(callee='1'),'unbound or recursive ItemId'),
      (main_fn,lambda x:first(x,'direct_call').update(generic_args=[1]),'not a closed direct call'),
      (main_fn,lambda x:first(x,'direct_call').update(callee=x[0]['item_id']),'unbound or recursive ItemId'),
      (main_fn,lambda x:first(x,'direct_call').update(op='indirect_call'),'unrecognized body op'),
      (main_fn,lambda x:first(x,'return').update(value={'const':{'type':'bool','bits':'0'}}),'return type mismatch'),
      (main_fn,lambda x:first(x,'return').update(value={'const':{'type':'u8','bits':'00'}}),'noncanonical bits'),
    ]
    for name,twist,message in tests:reject_packet(name,twist,message)
    wrong=deepcopy(reg)
    wrong['cases'][c]['closure']['root']='1'
    must_refuse(lambda:w.admit(wrong,c,payload,rootfn,names),'manifest call identity/signature graph mismatch')
    wrong=deepcopy(reg)
    wrong['compiler_sha256']='0'*64
    must_refuse(lambda:w.admit(wrong,c,payload,rootfn,names),'untrusted compiler provenance')
    tamper={**payload,'frugal-original.mir':payload['frugal-original.mir']+b'\0'}
    must_refuse(lambda:w.admit(reg,c,tamper,rootfn,names),'provenance mismatch')

    # Use real original packets to exercise cycle detection, with edited edges as
    # negative-only records, separate from any real/approved source-claims.
    levroot,levnames,levparts=load_receipt(root,'levels')
    graph={k:levparts[v] for k,v in levnames.items()}
    ids={k:w.Function(b).id for k,b in graph.items()}
    same=w.Function(graph['inherits::same'])
    def cycle(rows):
        ix=next(i for i,r in enumerate(rows) if r.get('op')=='return')
        assert same.params==['u8'] and same.result=='u8'
        rows[ix:ix+1]=[
            {'op':'direct_call','dst':0,'callee':ids['inherits::keep'],'args':[{'copy':0}],'generic_args':[]},
            {'op':'return','value':{'copy':0}}]
        rows[-1]['complete']+=1
    cycled=patch(graph['inherits::same'],cycle)
    must_refuse(lambda:w.packet_graph({**graph,'inherits::same':cycled},levroot),'call-closure cycle')
    hid='inherits::hidden'
    extra=patch(graph['inherits::same'],lambda r:r[0].update(name=hid,item_id='1'))
    must_refuse(lambda:w.packet_graph({**graph,hid:extra},levroot),'unreachable/extraneous packet')

    statuses='3 genuine original/mutant root receipts; 22 fail-closed negative checks'
    (out/'status.txt').write_text(statuses+'\n')
    print(statuses)


root=Path(sys.argv[2])
if sys.argv[1]=='seal':
    print(json.dumps(derive(root),indent=2))
elif sys.argv[1]=='test':
    run(root,Path(sys.argv[3]),json.loads(Path(sys.argv[4]).read_text(),object_pairs_hook=w.v1.dictionary))
else:
    raise SystemExit('seal or test')
