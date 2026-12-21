phase=unchanged-upstream-wide-main
original=tests/language/wide/src/main.rt
install -m 0444 "$original" "$receipt/wide.rt"
python3 - "$original" build/capsule/wide-mutant.rt <<'PY'
from pathlib import Path
import sys
x,y=map(Path,sys.argv[1:])
b=x.read_bytes()
assert b.count(b'total: add(0xffff_ffff_ffff_ffff, 2),')==1
y.write_bytes(b.replace(b'total: add(0xffff_ffff_ffff_ffff, 2),',b'total: add(0xffff_ffff_ffff_ffff, 1),'))
PY
install -m 0444 build/capsule/wide-mutant.rt "$receipt/"
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=(); mir_args=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir"); done
status() { set +e; (ulimit -f 100; $RUN_UNDER "$1") >"$2.stdout" 2>"$2.stderr"; rc=$?; set -e; printf '%s\n' "$rc" >"$2.status"; test ! -s "$2.stdout" && test ! -s "$2.stderr"; }
step_log() { local log=$1;shift; step "$@" >"$receipt/$log.log" 2>&1 || { cat "$receipt/$log.log" >&2; return 1; }; }
for v in original mutant; do
 phase="wide-$v-compiler"
 f="$original"; if [[ "$v" == mutant ]]; then f=build/capsule/wide-mutant.rt; fi
 step_log "$v-mir" "$compiler" "$stage" wide mir "${native_args[@]}" "$f"
 step_log "$v-object" "$compiler" "$stage" wide object --baseline "${native_args[@]}" "$f"
 step_log "$v-link" "$compiler" "$stage" wide link --unproved "${native_objects[@]}" "$stage/wide.object"
 install -m 0555 "$stage/wide.link" "$stage/k23-$v"
 install -m 0444 "$stage/wide.mir" "$receipt/$v.mir"
 readelf -h "$stage/k23-$v" > "$receipt/$v-elf.txt"
 sha256sum "$stage/k23-$v" >>"$receipt/native-elf.sha256"
 status "$stage/k23-$v" "$receipt/native-$v"
 for fn in main add distance sign; do
  $RUN_UNDER "$stage/wasmreader" entry "$stage/wide.mir" "wide::$fn" >"$receipt/$v-$fn.txt"
 done
 $RUN_UNDER "$stage/wasmreader" decl "$stage/wide.mir" wide::Sum >"$receipt/$v-layout.txt"
 (ulimit -f 2048; timeout --kill-after=10s 90s $RUN_UNDER "$compiler" interpret --crate-name wide --output "$stage/k23-interpreter-$v.txt" "${mir_args[@]}" "$stage/wide.mir") > "$receipt/interpreter-$v.stdout" 2>"$receipt/interpreter-$v.stderr"
 cp "$stage/k23-interpreter-$v.txt" "$receipt/interpreter-$v-result.txt"
 test ! -s "$receipt/interpreter-$v.stdout" && test ! -s "$receipt/interpreter-$v.stderr"
 cat "$receipt/$v-layout.txt" "$receipt/$v-add.txt" "$receipt/$v-distance.txt" "$receipt/$v-sign.txt" "$receipt/$v-main.txt"
done
test "$(cat "$receipt/native-original.status")" = 7 && test "$(cat "$receipt/native-mutant.status")" = 0
grep -Fx 'returned 7' "$receipt/interpreter-original-result.txt"
grep -Fx 'returned 0' "$receipt/interpreter-mutant-result.txt"
sha256sum "$receipt"/*.mir "$receipt"/*.rt "$receipt"/*-main.txt "$receipt"/*-layout.txt >"$receipt/mir-inputs.sha256"
phase=complete
