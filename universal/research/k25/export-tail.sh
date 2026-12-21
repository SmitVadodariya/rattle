phase=bind-original-packed-mir-provenance
python3 - "$RUNNER_TEMP" "$stage" "$receipt" <<'PY'
import hashlib
from zipfile import ZipFile
from pathlib import Path
import sys
r, stage, receipts=map(Path,sys.argv[1:])
for fn,pin,files in [
 ('operations-native.zip','20d6811f7c1b2724922c79964a3b1431d4371f76480f14e9542c40db07dffdb4',
    ('original.mir','mutant.mir','operations.rt','operations-mutant.rt','native-original.status','native-mutant.status','interpreter-original-result.txt','interpreter-mutant-result.txt')),
 ('wide-native.zip','8f02e54284984c353ce13879476b4f19cb37b199fa7e8a95a4b41027e0f32364',('original.mir',)),
]:
 f=r/fn
 assert hashlib.sha256(f.read_bytes()).hexdigest()==pin
 with ZipFile(f) as z:
  for n in files:
   b=z.read(n)
   assert len(b)<262144
   if n.endswith('.mir'):
    (stage/('outside-subset.mir' if fn=='wide-native.zip' else 'packed-'+n)).write_bytes(b)
   else:
    (receipts/n).write_bytes(b)
PY
install -m 0444 "$K25/export-v1.rt" "$receipt/export-v1.rt"
phase=typed-export-v1
for name in original mutant; do
 $RUN_UNDER "$stage/wasmreader" wasm32-wasi-preview1 "$stage/packed-$name.mir" operations::main >"$receipt/$name.jsonl.part" 2>"$receipt/$name-export.stderr"
 test ! -s "$receipt/$name-export.stderr"
 mv "$receipt/$name.jsonl.part" "$receipt/$name.jsonl"
done
if $RUN_UNDER "$stage/wasmreader" wasm32-wasi-preview1 "$stage/outside-subset.mir" wide::main >"$receipt/outside-subset.part" 2>"$receipt/outside-subset.rejection"; then
  echo 'Input beyond v1 admitted'; exit 1
fi
grep -F 'v1 rejects' "$receipt/outside-subset.rejection"
if grep -q '"complete":' "$receipt/outside-subset.part"; then
  echo 'On error an apparently complete packet was emitted';exit 1
fi
if $RUN_UNDER "$stage/wasmreader" x86_64-linux "$stage/packed-original.mir" operations::main >"$receipt/wrong-target.part" 2>"$receipt/wrong-target.rejection"; then
  echo 'Wrong target admitted'; exit 1
fi
test ! -s "$receipt/wrong-target.part"
grep -Fx 'unrecognized v1 target' "$receipt/wrong-target.rejection"
phase=emit-integrity-metadata
python3 - "$receipt" "$stage" "$compiler" "$RUNNER_TEMP/stage5-accepted.zip" <<'PY'
import json,hashlib,sys
from pathlib import Path
r, d, compiler, archive=map(Path,sys.argv[1:])
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
records={
 'schema':'rattle.typed-mir.provenance',
 'version':1,
 'target':'wasm32-wasi-preview1',
 'upstream':'3237c1496bb7566637d2bacf51c67d8c984d4e56',
 'compiler_sha256':sha(compiler),
 'compiler_archive_sha256':sha(archive),
 'typed_exporter_elf_sha256':sha(d/'wasmreader'),
 'typed_exporter_source_sha256':sha(r/'export-v1.rt'),
 'cases':{v:{
     'packet_sha256':sha(r/f'{v}.jsonl'),
     'packed_mir_sha256':sha(d/f'packed-{v}.mir'),
     'rattle_source_sha256':sha(r/f"{'operations' if v=='original' else 'operations-mutant'}.rt"),
     'native_status_digest':sha(r/f'native-{v}.status'),
     'interpreter_status_digest':sha(r/f'interpreter-{v}-result.txt')
 } for v in ('original','mutant')}
}
(r/'provenance.json').write_text(json.dumps(records,indent=2)+'\n')
for v in ('original','mutant'):
 (r/f'{v}.mir').write_bytes((d/f'packed-{v}.mir').read_bytes())
 print((r/f'{v}.jsonl').read_text(),end='')
print(json.dumps(records))
PY
phase=complete
