"""Independent receipt verifier for an observation, not a borrowed-call admission API."""
from pathlib import Path
from hashlib import sha256
import json
import sys
from zipfile import ZipFile, Path as ZipPath

ARCHIVE='298a219e1e931079fbb9eb93b0d690071832a2efc0d3e4bc91db9e54be52bd0b'
SOURCE='933b9d6e37d0a22f54e34a9a0d6b4802faea5e14d924bfe899b6d4bc1ea9b3ee'
COMPILER='f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0'
COMPILER_ARCHIVE='296aadda92b9371d75bcb51f642f4d8d1b000f59680c35b117fb8852aeb4c497'
CALLER='1549270813374433682'
CALLEE='15483147634422997013'
OPTION='17723169604853152851'


def digest(data):
    return sha256(data).hexdigest()


def unique(pairs):
    d={}
    for k,v in pairs:
        assert k not in d,'duplicate machine record'
        d[k]=v
    return d


def rows(z,name):
    raw=(z/name).read_bytes()
    assert len(raw)<8192 and raw.endswith(b'\n')
    return [json.loads(l,object_pairs_hook=unique) for l in raw.decode('ascii').splitlines()]


def verify(bundle):
    assert digest(bundle.read_bytes())==ARCHIVE,'untrusted transport'
    with ZipFile(bundle) as z:
        assert len(z.namelist())==len(set(z.namelist())) and len(z.namelist())<80
        d=ZipPath(z)
        assert digest((d/'original-variants.rt').read_bytes())==SOURCE
        pins=(d/'compiler.sha256').read_text().splitlines()
        assert len(pins)==2 and [s.split()[0] for s in pins]==[COMPILER,COMPILER_ARCHIVE]
        before=(d/'original-variants.rt').read_bytes()
        witness=(d/'negative-overlap.rt').read_bytes()
        assert before.count(b'    change(&mut byte);\n    byte\n')==1
        assert witness==before.replace(b'    change(&mut byte);\n    byte\n',
                          b'    let held = &byte;\n    change(&mut byte);\n    *held\n')
        original=rows(d,'original.jsonl')
        assert [x['kind'] for x in original]==[
            'source-formal','erased-parameters','source-root-check','source-loan',
            'source-call','source-solver','packed-call','packed-closure']
        formal,erased,root,loan,call,solved,packed,closure=original
        assert formal==dict(kind='source-formal',id=CALLEE,mode='unique',referent=OPTION,
                           argument='u8',lifetime='declared:0',result='unit')
        assert erased==dict(kind='erased-parameters',id=CALLEE,parameters=1,type='nonnull')
        assert root==dict(kind='source-root-check',root=1,home='stack',mutable=True,pinned=False,
                          projected=False,referent_type_matches=True,root_type_matches=True)
        assert loan==dict(kind='source-loan',id=CALLER,point=4,root=1,destination=3,loan=0,
                          mode='unique',referent=OPTION,lifetime='inferred')
        assert call==dict(kind='source-call',id=CALLER,callee=CALLEE,point=5,argument=3,
                          transfer='move',loan=0,origins=1,lifetime_arguments=1,
                          loan_in_call_origin=True,loan_in_after_origin=True,
                          given_to_caller_after=False,input_used_after=False)
        assert solved==dict(kind='source-solver',items=1,loans=1,path_dependent=False,lenient=False,complete=True)
        assert packed==dict(kind='packed-call',callee=CALLEE,argument=3,destination=4)
        assert closure==dict(kind='packed-closure',caller=CALLER,calls=1)
        assert rows(d,'conflict.jsonl')==[dict(kind='refusal',diagnostic='overlap-with-live-shared-loan')]
        m=rows(d,'metadata.jsonl')
        assert len(m)==7 and m[-1]==dict(kind='metadata-control',complete=True)
        srcs=[('shared','shared','declared:0'),('unique','unique','declared:0'),('static_unique','unique','static')]
        ids=set()
        for a,b,(name,access,lifetime) in zip(m[::2],m[1::2],srcs):
            i=a['id']
            assert i.isdecimal() and i not in ids
            ids.add(i)
            assert a==dict(kind='ambiguity-control',name=name,id=i,mode=access,referent='u8',lifetime=lifetime)
            assert b==dict(kind='erased-parameters',id=i,parameters=1,type='nonnull')
        for mode in ('original','metadata','conflict'):
            assert (d/(mode+'.stderr')).read_bytes()==b''
        for engine,out in [('native','27\n'),('interpreter','returned 27\n')]:
            assert (d/(engine+'.status')).read_text()==out
            for channel in ('stdout','stderr'):
                assert (d/(engine+'.'+channel)).read_bytes()==b''
        sha_files={n:digest((d/n).read_bytes()) for n in ('original-variants.rt','variants.interface',
                    'variants.mir','observe.mir','borrowmeta.mir','borrow-observer.rt','metadata.rt',
                    'observe-native.rt','negative-overlap.rt','original.jsonl','metadata.jsonl','conflict.jsonl')}
        return {'archive_sha256':ARCHIVE,'compiler_sha256':COMPILER,'status':27,
                'hashes':sha_files,'original':original,'metadata':m,'conflict':rows(d,'conflict.jsonl')}


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))
