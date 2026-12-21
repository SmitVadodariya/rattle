phase=bind-packed-two-crate-input
python3 - "$RUNNER_TEMP" "$stage" "$receipt" <<'PY'
import hashlib
from zipfile import ZipFile
from pathlib import Path
import sys
r,d,o=map(Path,sys.argv[1:])
def extract(fn,pin,files):
 f=r/fn
 assert hashlib.sha256(f.read_bytes()).hexdigest()==pin
 with ZipFile(f) as z:
  for k,dest in files.items():
   b=z.read(k);assert len(b)<262144
   dest.write_bytes(b)
inputs={f'{v}-{k}.mir':d/f'{v}-{k}.mir' for v in ('original','mutant') for k in ('app','records')}
inputs.update({k:o/k for k in ('app.rt','records.rt','records-mutant.rt','native-original.status','native-mutant.status','interpreter-original-result.txt','interpreter-mutant-result.txt')})
extract('padded-native.zip','0441c3f71bd5cd756c315919d055c53afa5557965137533730cb00172220acfe',inputs)
extract('wide-native.zip','8f02e54284984c353ce13879476b4f19cb37b199fa7e8a95a4b41027e0f32364',{'original.mir':d/'too-wide.mir'})
PY
install -m 0444 "$K26/export-v2.rt" "$receipt/export-v2.rt"
phase=export-actual-typed-aggregate-and-calls
capture() {
  local name=$1 input=$2 sym=$3 mode=$4
  $RUN_UNDER "$stage/wasmreader" wasm32-wasi-preview1 "$stage/$input" "$sym" "$mode" >"$receipt/$name.jsonl.part" 2>"$receipt/$name.stderr"
  test ! -s "$receipt/$name.stderr"
  mv "$receipt/$name.jsonl.part" "$receipt/$name.jsonl"
}
for v in original mutant; do
 capture "$v-app" "$v-app.mir" app::main function
 capture "$v-producer" "$v-records.mir" records::record function
 capture "$v-layout" "$v-records.mir" records::Record layout
done
if $RUN_UNDER "$stage/wasmreader" wasm32-wasi-preview1 "$stage/too-wide.mir" wide::Sum layout >"$receipt/wide-layout.part" 2>"$receipt/wide-layout.rejection"; then echo 'wide layout admitted'; exit 1; fi
! grep -q '"complete":' "$receipt/wide-layout.part"
grep -F 'v2 excludes' "$receipt/wide-layout.rejection"
if $RUN_UNDER "$stage/wasmreader" rv64-linux-lp64d "$stage/original-app.mir" app::main function >"$receipt/rv64.part" 2>"$receipt/rv64.rejection"; then echo 'wrong ISA admitted'; exit 1; fi
test ! -s "$receipt/rv64.part"
grep -Fx 'unrecognized v2 target' "$receipt/rv64.rejection"
phase=emit-integrity-registry
python3 - "$receipt" "$stage" "$compiler" "$RUNNER_TEMP/stage5-accepted.zip" <<'PY'
import json,hashlib,sys
from pathlib import Path
r,d,c,archive=map(Path,sys.argv[1:])
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
cases={}
for v in ('original','mutant'):
 art={f'{k}_packet':r/f'{v}-{k}.jsonl' for k in ('app','producer','layout')}
 art['app_packed_mir']=d/f'{v}-app.mir'
 art['records_packed_mir']=d/f'{v}-records.mir'
 art['app_source']=r/'app.rt'
 art['records_source']=r/('records.rt' if v=='original' else 'records-mutant.rt')
 art['native_status']=r/f'native-{v}.status'
 art['interpreter_status']=r/f'interpreter-{v}-result.txt'
 cases[v]={k:sha(f) for k,f in art.items()}
 for k in ('app','records'):
  (r/f'{v}-{k}.mir').write_bytes((d/f'{v}-{k}.mir').read_bytes())
 for k in ('app','producer','layout'):
  print((r/f'{v}-{k}.jsonl').read_text(),end='')
registry={'schema':'rattle.typed-mir.provenance','version':2,'target':'wasm32-wasi-preview1',
          'upstream':'3237c1496bb7566637d2bacf51c67d8c984d4e56','compiler_sha256':sha(c),
          'compiler_archive_sha256':sha(archive),'typed_exporter_elf_sha256':sha(d/'wasmreader'),
          'typed_exporter_source_sha256':sha(r/'export-v2.rt'),'cases':cases}
(r/'provenance.json').write_text(json.dumps(registry,indent=2)+'\n')
print(json.dumps(registry))
PY
phase=complete
