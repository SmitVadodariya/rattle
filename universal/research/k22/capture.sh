phase=padded-upstream-sources
main=tests/language/padded/app/src/main.rt
records=tests/language/padded/records/src/lib.rt
install -m 0444 "$main" "$receipt/app.rt"
install -m 0444 "$records" "$receipt/records.rt"
python3 - "$records" build/capsule/records-mutant.rt <<'PY'
from pathlib import Path
import sys
x,y=map(Path,sys.argv[1:])
b=x.read_bytes()
assert b.count(b'after: 4,')==1
y.write_bytes(b.replace(b'after: 4,',b'after: 5,'))
PY
install -m 0444 build/capsule/records-mutant.rt "$receipt/"
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=(); mir_args=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir"); done
status() { set +e; (ulimit -f 100; $RUN_UNDER "$1") >"$2.stdout" 2>"$2.stderr"; rc=$?; set -e; printf '%s\n' "$rc" >"$2.status"; test ! -s "$2.stdout" && test ! -s "$2.stderr"; }
step_log() { local log=$1;shift; step "$@" >"$receipt/$log.log" 2>&1 || { cat "$receipt/$log.log" >&2; return 1; }; }
for v in original mutant; do
 phase="unchanged-padded-app-$v"
 f="$records"; if [[ "$v" == mutant ]]; then f=build/capsule/records-mutant.rt; fi
 for k in interface codegen-interface mir; do
  step_log "$v-records-$k" "$compiler" "$stage" records "$k" "${native_args[@]}" "$f"
 done
 step_log "$v-records-object" "$compiler" "$stage" records object --baseline "${native_args[@]}" "$f"
 imported=(--interface "$stage/records.interface" --codegen-interface "$stage/records.codegen-interface")
 step_log "$v-app-mir" "$compiler" "$stage" app mir "${native_args[@]}" "${imported[@]}" "$main"
 step_log "$v-app-object" "$compiler" "$stage" app object --baseline "${native_args[@]}" "${imported[@]}" "$main"
 step_log "$v-app-link" "$compiler" "$stage" app link --unproved "${native_objects[@]}" "$stage/records.object" "$stage/app.object"
 install -m 0555 "$stage/app.link" "$stage/k22-$v"
 install -m 0444 "$stage/app.mir" "$receipt/$v-app.mir"
 install -m 0444 "$stage/records.mir" "$receipt/$v-records.mir"
 readelf -h "$stage/k22-$v" > "$receipt/$v-elf.txt"
 sha256sum "$stage/k22-$v" >>"$receipt/native-elf.sha256"
 status "$stage/k22-$v" "$receipt/native-$v"
 $RUN_UNDER "$stage/wasmreader" entry "$stage/app.mir" app::main >"$receipt/$v-main.txt"
 $RUN_UNDER "$stage/wasmreader" entry "$stage/records.mir" records::record >"$receipt/$v-record.txt"
 $RUN_UNDER "$stage/wasmreader" decl "$stage/records.mir" records::Record >"$receipt/$v-layout.txt"
 (ulimit -f 2048; timeout --kill-after=10s 90s $RUN_UNDER "$compiler" interpret --crate-name app --output "$stage/k22-interpreter-$v.txt" "${mir_args[@]}" "$stage/records.mir" "$stage/app.mir") > "$receipt/interpreter-$v.stdout" 2>"$receipt/interpreter-$v.stderr"
 cp "$stage/k22-interpreter-$v.txt" "$receipt/interpreter-$v-result.txt"
 test ! -s "$receipt/interpreter-$v.stdout" && test ! -s "$receipt/interpreter-$v.stderr"
 cat "$receipt/$v-layout.txt" "$receipt/$v-record.txt" "$receipt/$v-main.txt"
done
phase=resolve-direct-dependency-calls
$RUN_UNDER "$stage/wasmreader" index "$stage/core.mir" >"$receipt/core.symbols.tsv"
python3 - "$receipt" <<'PY'
import re,sys
from pathlib import Path
r=Path(sys.argv[1])
ids=set(re.findall(r'^DIRECT:(\d+)$',(r/'original-main.txt').read_text(),re.M))
names=[(s.split('\t',2)[1:]) for s in (r/'core.symbols.tsv').read_text().splitlines() if s.startswith('F\t')]
out='\n'.join('\t'.join(q) for q in names if q[0] in ids)
(r/'original-core-calls.tsv').write_text(out+'\n');print(out)
PY
while IFS=$'\t' read -r id symbol; do
 if [[ -n "$id" && "$id" =~ ^[0-9]+$ ]]; then
  $RUN_UNDER "$stage/wasmreader" entry "$stage/core.mir" "$symbol" >"$receipt/core-$id.txt"
 fi
done <"$receipt/original-core-calls.tsv"
test "$(cat "$receipt/native-original.status")" = 0 && test "$(cat "$receipt/native-mutant.status")" = 1
grep -Fx 'returned 0' "$receipt/interpreter-original-result.txt"
grep -Fx 'returned 1' "$receipt/interpreter-mutant-result.txt"
sha256sum "$receipt"/*.mir "$receipt"/*.rt "$receipt"/*-main.txt "$receipt"/*-layout.txt >"$receipt/mir-inputs.sha256"
phase=complete
