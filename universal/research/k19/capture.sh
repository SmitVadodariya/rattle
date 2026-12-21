phase=source-capture-original-core-arithmetic-and-printer-drop
dump() { $RUN_UNDER "$stage/wasmreader" "$1" "$stage/$2.mir" "$3" >"$receipt/$4.txt"; }
dump entry core 'core::num::unsigned::arithmetic::impl-u32::wrapping_mul' wrapping-mul
dump entry core 'core::num::unsigned::arithmetic::impl-u32::wrapping_add' wrapping-add
dump entry core 'core::option::Option::impl-Drop::drop' option-drop
dump decl core 'core::option::Option::impl-Drop' option-drop-impl
dump entry std 'std::fmt::printing::Printer::impl-Drop::drop' printer-drop
dump decl std 'std::fmt::printing::Printer::impl-Drop' printer-drop-impl
$RUN_UNDER "$stage/wasmreader" entry build/capsule/scalar040.mir 'scalar040::main' >"$receipt/original-main.txt"
$RUN_UNDER "$stage/wasmreader" entry build/capsule/scalar040.mir 'scalar040::scalar' >"$receipt/original-scalar.txt"
phase=native-seed-only-source-change
python3 - "$RUNNER_TEMP/native040.zip" "$receipt" <<'PY'
from zipfile import ZipFile
from pathlib import Path
from hashlib import sha256
import sys
p,d=map(Path,sys.argv[1:])
assert sha256(p.read_bytes()).hexdigest()=='5863d0601d2fee19056e1b2b02a660d8402a5202e5f332ae65abb4f2e8087861'
with ZipFile(p) as z:s=z.read('original-main.rt')
assert sha256(s).hexdigest()=='710dbe4f7b13fa5c00193243ff2118a5b16d933024f6aff2fa1943dd6350006f'
old=b'let mut seed = 39u32;';new=b'let mut seed = 40u32;'
assert s.count(old)==1
(d/'original-main.rt').write_bytes(s)
(d/'mutant-main.rt').write_bytes(s.replace(old,new))
Path('build/capsule/original-main.rt').write_bytes(s.replace(old,new))
PY
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object");done
step "$compiler" "$stage" scalar040 mir "${native_args[@]}" build/capsule/original-main.rt >"$receipt/mutant.mir.log" 2>&1 || { cat "$receipt/mutant.mir.log" >&2; exit 1; }
step "$compiler" "$stage" scalar040 object --baseline "${native_args[@]}" build/capsule/original-main.rt >"$receipt/mutant.object.log" 2>&1 || { cat "$receipt/mutant.object.log" >&2; exit 1; }
step "$compiler" "$stage" scalar040 link --unproved "${native_objects[@]}" "$stage/scalar040.object" >"$receipt/mutant.link.log" 2>&1 || { cat "$receipt/mutant.link.log" >&2; exit 1; }
install -m 0555 "$stage/scalar040.link" "$stage/new040"
$RUN_UNDER "$stage/wasmreader" entry "$stage/scalar040.mir" 'scalar040::main' >"$receipt/mutant-main.txt"
(ulimit -f 2048; $RUN_UNDER "$stage/new040") >"$receipt/mutant-native.txt" 2>"$receipt/mutant-native.stderr"
test ! -s "$receipt/mutant-native.stderr" && test "$(wc -l < "$receipt/mutant-native.txt")" -eq 65585
python3 - "$RUNNER_TEMP/native040.zip" "$receipt" <<'PY'
from zipfile import ZipFile
from hashlib import sha256
from pathlib import Path
import json,sys, itertools
p,d=map(Path,sys.argv[1:]); mask=2**32-1
with ZipFile(p) as z:a=z.read('observed.txt')
b=(d/'mutant-native.txt').read_bytes()
assert sha256(a).hexdigest()=='9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da'
x=a.splitlines();y=b.splitlines()
assert x[:49]==y[:49] and x[49:]!=y[49:]
s=40
for raw in y[49:]:
 s=(s*1664525+1013904223)&mask; seed_a=s
 s=(s*1664525+1013904223)&mask
 assert int(raw)==((seed_a+s)*s)&mask
z={'original_stdout_sha':sha256(a).hexdigest(),'mutated_stdout_sha':sha256(b).hexdigest(),
   'changed_lines':sum(p!=q for p,q in zip(x,y)), 'first_changed_line':next(i+1 for i,(p,q) in enumerate(zip(x,y)) if p!=q),
   'source_mutation_only':'LCG initial seed 39 to 40','stdout_lines':len(y),'mutant_mir_sha':sha256((d/'mutant-main.txt').read_bytes()).hexdigest()}
(d/'mutation-receipt.json').write_text(json.dumps(z,indent=2)+'\n');print(json.dumps(z))
PY
sha256sum "$receipt"/*.txt >"$receipt/body-pins.txt"
phase=complete
