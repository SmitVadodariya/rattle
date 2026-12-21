"""Read back this exact compiler-linked observation; never admit borrowed code."""
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

PIN='a4afb715366780547f241982df70fef8ace400949b9c2870cce8aa3d568a023d'
SOURCE='933b9d6e37d0a22f54e34a9a0d6b4802faea5e14d924bfe899b6d4bc1ea9b3ee'
COMPILER='f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0'
COMPILER_ARCHIVE='296aadda92b9371d75bcb51f642f4d8d1b000f59680c35b117fb8852aeb4c497'
CALLER='1549270813374433682'
CALLEE='15483147634422997013'
TYPE='17723169604853152851'


def same_keys(pairs):
    result={}
    for key,value in pairs:
        assert key not in result,'duplicate property'
        result[key]=value
    return result


def sha(b):
    return hashlib.sha256(b).hexdigest()


def records(z,name):
    b=z.read(name)
    assert len(b)<65536 and (not b or b.endswith(b'\n'))
    return [json.loads(l,object_pairs_hook=same_keys) for l in b.decode('ascii').splitlines()]


def verify(zip_path):
    assert sha(zip_path.read_bytes())==PIN,'not the pinned runner transport'
    with ZipFile(zip_path) as z:
        names=z.namelist()
        assert len(names)==len(set(names)) and len(names)<100
        assert sha(z.read('original-variants.rt'))==SOURCE
        assert [line.split()[0] for line in z.read('compiler.sha256').decode().splitlines()]==[COMPILER,COMPILER_ARCHIVE]
        original=records(z,'original.jsonl')
        expected=list(('checked-packed-binding','checked-packed-binding','source-formal',
                       'erased-parameters','source-root-check','source-loan','source-call','source-solver',
                       'packed-call','packed-closure','official-layout','native-evidence-only'))
        assert [x['kind'] for x in original]==expected
        bindings=original[:2]
        assert bindings==[
           dict(kind='checked-packed-binding',role='caller',id=CALLER,exact_bytes=True),
           dict(kind='checked-packed-binding',role='callee',id=CALLEE,exact_bytes=True)]
        assert original[2]==dict(kind='source-formal',id=CALLEE,mode='unique',referent=TYPE,
                                 argument='u8',lifetime='declared:0',result='unit')
        assert original[3]==dict(kind='erased-parameters',id=CALLEE,parameters=1,type='nonnull')
        assert original[4]==dict(kind='source-root-check',root=1,home='stack',mutable=True,pinned=False,
                                 projected=False,referent_type_matches=True,root_type_matches=True)
        assert original[5]==dict(kind='source-loan',id=CALLER,point=4,root=1,destination=3,loan=0,
                                 mode='unique',referent=TYPE,lifetime='inferred')
        assert original[6]==dict(kind='source-call',id=CALLER,callee=CALLEE,point=5,argument=3,
                                 transfer='move',loan=0,origins=1,lifetime_arguments=1,
                                 loan_in_call_origin=True,loan_in_after_origin=True,
                                 given_to_caller_after=False,input_used_after=False)
        assert original[7]==dict(kind='source-solver',items=1,loans=1,path_dependent=False,lenient=False,complete=True)
        assert original[8]==dict(kind='packed-call',callee=CALLEE,argument=3,destination=4,path='root/0/2')
        assert original[9]==dict(kind='packed-closure',caller=CALLER,calls=1)
        assert original[10]==dict(kind='official-layout',authority='rattle-x86_64-linux',referent=TYPE,term=1,
                                  size=2,align=1,pointer_size=8,pointer_align=8,tag_at=0,
                                  tag_bytes=1,none=0,some=1,some_field_at=1)
        assert original[11]==dict(kind='native-evidence-only',target='x86_64-linux',target_borrow_authorized=False)
        assert records(z,'wrong-target.jsonl.part')==original[:-1]
        assert z.read('wrong-target.rejection')==b'no official layout authority for requested target\n'
        source=z.read('original-variants.rt')
        for part,old,new,partial in (
            ('caller',b'    change(&mut byte);\n    byte\n',
                      b'    change(&mut byte);\n    change(&mut byte);\n    byte\n',[]),
            ('callee',b'    *byte = Some(1);\n',b'    *byte = Some(2);\n',bindings[:1])
        ):
            assert source.count(old)==1
            assert z.read(f'mismatch-{part}.rt')==source.replace(old,new)
            assert z.read(f'mismatch-{part}.mir')!=z.read('variants.mir')
            assert records(z,f'mismatch-{part}.jsonl.part')==partial
            assert z.read(f'mismatch-{part}.rejection')==b'official checked/packed bytes differ\n'
        assert records(z,'conflict.jsonl')==[dict(kind='refusal',diagnostic='overlap-with-live-shared-loan')]
        controls=records(z,'metadata.jsonl')
        assert len(controls)==7 and controls[-1]==dict(kind='metadata-control',complete=True)
        assert [(controls[i]['mode'],controls[i]['lifetime']) for i in (0,2,4)]==[
            ('shared','declared:0'),('unique','declared:0'),('unique','static')]
        assert all(controls[i]==dict(kind='erased-parameters',id=controls[i-1]['id'],parameters=1,type='nonnull')
                   for i in (1,3,5))
        for name,out in (('native','27\n'),('interpreter','returned 27\n')):
            assert z.read(f'{name}.status').decode()==out
            assert z.read(f'{name}.stdout')==z.read(f'{name}.stderr')==b''
        hashes={n:sha(z.read(n)) for n in ('original-variants.rt','variants.mir','variants.interface',
              'observe.mir','borrowmeta.mir','mismatch-callee.mir','mismatch-caller.mir',
              'borrow-observer.rt','original.jsonl','wrong-target.jsonl.part','metadata.jsonl')}
        return dict(transport=PIN,observed=original,hashes=hashes,native_status=27,
                    rejected=['rewritten caller','rewritten callee','borrow overlap','wrong layout target'],
                    pending=['same-pass compiler capability','official Wasm/RV64 layout authority'])


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))
