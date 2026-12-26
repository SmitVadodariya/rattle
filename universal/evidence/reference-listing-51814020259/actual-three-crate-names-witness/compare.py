#!/usr/bin/env python3
"""Usage: python compare.py A.zip B.zip cold-prefix-size-receipt.zip previous-failed-capture.zip"""
import collections,hashlib,json,pathlib,re,sys,zipfile
H=lambda b:hashlib.sha256(b).hexdigest()
Z={}; checks={}
for label,arg,expected in zip(['A','B','cold','previous'],sys.argv[1:],['47faae391e162c469509001cb96c2d901be9139a39bf3a72186c2762678eeb76','9ebfbfef1dd93443605eba0422443b931a8e923b1d3af05cb77ca374a80f66dc','ce41a4378cea43fbd8e83f62c91724edc7628972486f0cf2e767b84616361b9b','1ac8a12d2fc8b248f3dfc92732d7c12f7af56b70a0c31067c50ea4f958eb9acf']):
 p=pathlib.Path(arg); z=zipfile.ZipFile(p); assert H(p.read_bytes())==expected and not z.testzip() and len(z.namelist())==len(set(z.namelist()))
 Z[label]=z;checks[label]={'sha256':expected,'bytes':p.stat().st_size,'members_crc_ok':len(z.namelist())}
assert len(Z)==4
J=lambda z,k:json.loads(Z[z].read(k))
m={k:J(k,'after-names-manifest.json' if k=='cold' else 'captured-work-manifest.json') for k in Z}
raw={k:Z[k].read('Lib.antt') for k in ('A','B')}
def compare(x,y):
 a,b=m[x],m[y]; assert a.keys()==b.keys() and len(a)==843
 delta=[k for k in sorted(a) if a[k]!=b[k]]
 sem=[k for k in a if a[k]['type']=='file' and not k.endswith('.log')]
 sd=sorted(set(delta)&set(sem));assert len(sem)==748 and sd==['src/Lib.antt']
 return {'all_paths':len(a),'exact_entries':len(a)-len(delta),'delta':delta,'semantic_exact':len(sem)-len(sd),'semantic_total':len(sem)}
inputs={k:J(k,'capture-inputs.json') for k in raw}
assert {k:v for k,v in inputs['A'].items() if k!='witness_label'}=={k:v for k,v in inputs['B'].items() if k!='witness_label'}
assert inputs['A']['identity']['cold_early_manifest_sha']==H(Z['cold'].read('after-names-manifest.json'))
assert inputs['A']['identity']['fixture_sha']==H(Z['A'].read('fixture.rt')) and Z['A'].read('fixture.rt')==Z['B'].read('fixture.rt')==Z['cold'].read('fixture.rt')
assert Z['A'].read('crates')==Z['B'].read('crates')==Z['cold'].read('crates')
assert Z['A'].read('observed-witness-stage0.sh')==Z['B'].read('observed-witness-stage0.sh')
for k in raw:
 assert H(raw[k])==m[k]['src/Lib.antt']['sha']==J(k,'raw-witness.json')['record']['sha']
 c=J(k,'capture-comparison.json')
 assert not c['all_semantic_bytes_exact'] and c['semantic_added']==c['semantic_missing']==[] and c['old_rejected_raw_sha']==m['previous']['src/Lib.antt']['sha'] and c['old_cold_raw_sha']==m['cold']['src/Lib.antt']['sha']
lines={k:v.splitlines(keepends=True) for k,v in raw.items()};a,b=lines.values()
assert a!=b and collections.Counter(a)==collections.Counter(b) and len(a)==len(set(a))==185 and all(re.fullmatch(rb'pub mod [A-Za-z_0-9]+\n',l) for l in a)
diff=[i for i in range(len(a)) if a[i]!=b[i]]
assert len(diff)%2==0
swaps=[]
for i,j in zip(diff[::2],diff[1::2]):
 assert j==i+1 and a[i]==b[j] and a[j]==b[i]
 swaps.append({'positions_1_based':[i+1,j+1],'A_first':a[i].decode().strip(),'B_first':b[i].decode().strip()})
print(json.dumps({'archive_integrity':checks,'raw_sha256':{k:v['src/Lib.antt']['sha'] for k,v in m.items()},'path_comparisons':{i+' vs '+j:compare(i,j) for i,j in [('A','B'),('A','cold'),('B','cold'),('A','previous'),('B','previous')]},'input_identity':inputs['A']['identity'],'verified_source_file_count':inputs['A']['source_file_count'],'byte_equal_fixture_crates_AB_vs_cold':True,'new_raw_each_bytes':len(raw['A']),'raw_lines_per_file':len(a),'unique_new_declarations':len(set(a)),'line_positions_differ':len(diff),'adjacent_transpositions':swaps,'frontend_termination':{k:J(k,'termination.json') for k in raw},'new_phase':{k:J(k,'captured-boundary.json') for k in raw},'old_raw_contents_available':False,'original_gate_pass':False,'resume_tested':False,'new_semantic_equivalence_not_asserted':True},sort_keys=True,indent=2))
