phase=upstream-source-and-independent-mutation
original=tests/programs/operations/src/main.rt
status() { set +e; (ulimit -f 100; $RUN_UNDER "$1") >"$2.stdout" 2>"$2.stderr"; rc=$?; set -e; printf '%s\n' "$rc" >"$2.status"; test ! -s "$2.stdout" && test ! -s "$2.stderr"; }
sha256sum "$original" >"$receipt/upstream-source.sha256"
install -m 0444 "$original" "$receipt/operations.rt"
python3 - "$original" build/capsule/operations-mutant.rt <<'PY'
from pathlib import Path
import sys
x,y=map(Path,sys.argv[1:])
b=x.read_bytes()
assert b.count(b'store(with_addr(start, address), 7)')==1 and b.count(b'result \xe2\x89\xa1 7')==1
# The contract tracks the return status, so the native test keeps the premise
# in sync; the only executable change is a new stored byte.
b=b.replace(b'store(with_addr(start, address), 7)',b'store(with_addr(start, address), 221)').replace(b'result \xe2\x89\xa1 7',b'result \xe2\x89\xa1 221')
y.write_bytes(b)
PY
install -m 0444 build/capsule/operations-mutant.rt "$receipt/"
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=(); mir_args=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir"); done
for v in original mutant; do
 phase="original-operations-$v"
 f="$original"; if [[ "$v" == mutant ]]; then f=build/capsule/operations-mutant.rt; fi
 step "$compiler" "$stage" operations mir "${native_args[@]}" "$f" >"$receipt/$v-mir.stderr" 2>&1 || { cat "$receipt/$v-mir.stderr" >&2; exit 1; }
 step "$compiler" "$stage" operations object --baseline "${native_args[@]}" "$f" >"$receipt/$v-object.stderr" 2>&1 || { cat "$receipt/$v-object.stderr" >&2; exit 1; }
 step "$compiler" "$stage" operations link --unproved "${native_objects[@]}" "$stage/operations.object" >"$receipt/$v-link.stderr" 2>&1 || { cat "$receipt/$v-link.stderr" >&2; exit 1; }
 install -m 0555 "$stage/operations.link" "$stage/k21-$v"
 install -m 0444 "$stage/operations.mir" "$receipt/$v.mir"
 readelf -h "$stage/k21-$v" > "$receipt/$v-elf.txt"
 sha256sum "$stage/k21-$v" >>"$receipt/native-elf.sha256"
 status "$stage/k21-$v" "$receipt/native-$v"
 $RUN_UNDER "$stage/wasmreader" entry "$stage/operations.mir" operations::main >"$receipt/$v-main.txt"
 (ulimit -f 2048; timeout --kill-after=10s 90s $RUN_UNDER "$compiler" interpret --crate-name operations --output "$stage/k21-interpreter-$v.txt" "${mir_args[@]}" "$stage/operations.mir") > "$receipt/interpreter-$v.stdout" 2>"$receipt/interpreter-$v.stderr"
 cp "$stage/k21-interpreter-$v.txt" "$receipt/interpreter-$v-result.txt"
 test ! -s "$receipt/interpreter-$v.stdout" && test ! -s "$receipt/interpreter-$v.stderr"
 cat "$receipt/$v-main.txt"
done
test "$(cat "$receipt/native-original.status")" = 7 && test "$(cat "$receipt/native-mutant.status")" = 221
grep -Fx 'returned 7' "$receipt/interpreter-original-result.txt"
grep -Fx 'returned 221' "$receipt/interpreter-mutant-result.txt"
sha256sum "$receipt"/*.mir "$receipt"/*.rt "$receipt"/*-main.txt >"$receipt/mir-inputs.sha256"
phase=complete
