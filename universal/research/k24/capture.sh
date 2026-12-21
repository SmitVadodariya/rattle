phase=unchanged-aligned-library
source=tests/language/aligned/proved/src/lib.rt
install -m 0444 "$source" "$receipt/proved-lib.rt"
install -m 0444 "$K24/observe.rt" "$receipt/observe.rt"
install -m 0444 "$K24/observe.rt" build/capsule/observe.rt
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=(); mir_args=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir"); done
step_log() { local log=$1;shift; step "$@" >"$receipt/$log.log" 2>&1 || { cat "$receipt/$log.log" >&2; return 1; }; }
for f in interface codegen-interface mir; do
 step_log "proved-$f" "$compiler" "$stage" proved "$f" "${native_args[@]}" "$source"
done
step_log proved-object "$compiler" "$stage" proved object --baseline "${native_args[@]}" "$source"
imported=(--interface "$stage/proved.interface" --codegen-interface "$stage/proved.codegen-interface")
phase=compiler-observation-caller
step_log observer-mir "$compiler" "$stage" observe mir "${native_args[@]}" "${imported[@]}" build/capsule/observe.rt
step_log observer-object "$compiler" "$stage" observe object --baseline "${native_args[@]}" "${imported[@]}" build/capsule/observe.rt
step_log observer-link "$compiler" "$stage" observe link --unproved "${native_objects[@]}" "$stage/proved.object" "$stage/observe.object"
install -m 0555 "$stage/observe.link" "$stage/observe"
install -m 0444 "$stage/observe.mir" "$receipt/observe.mir"
install -m 0444 "$stage/proved.mir" "$receipt/proved.mir"
$RUN_UNDER "$stage/wasmreader" entry "$stage/proved.mir" proved::reset >"$receipt/reset.txt"
$RUN_UNDER "$stage/wasmreader" decl "$stage/proved.mir" proved::Line >"$receipt/layout.txt"
$RUN_UNDER "$stage/wasmreader" entry "$stage/observe.mir" observe::main >"$receipt/main.txt"
cat "$receipt"/{layout,reset,main}.txt
readelf -h "$stage/observe" > "$receipt/native-elf.txt"
sha256sum "$stage/observe" >"$receipt/native-elf.sha256"
set +e
(ulimit -f 100; $RUN_UNDER "$stage/observe") >"$receipt/native.stdout" 2>"$receipt/native.stderr"
rc=$?;set -e
printf '%s\n' "$rc" >"$receipt/native.status"
test "$rc" = 0 && test ! -s "$receipt/native.stdout" && test ! -s "$receipt/native.stderr"
phase=interpreter-observation-caller
(ulimit -f 2048; timeout --kill-after=10s 90s $RUN_UNDER "$compiler" interpret --crate-name observe --output "$stage/k24-interpreter.txt" "${mir_args[@]}" "$stage/proved.mir" "$stage/observe.mir") >"$receipt/interpreter.stdout" 2>"$receipt/interpreter.stderr"
cp "$stage/k24-interpreter.txt" "$receipt/interpreter-result.txt"
grep -Fx 'returned 0' "$receipt/interpreter-result.txt"
test ! -s "$receipt/interpreter.stdout" && test ! -s "$receipt/interpreter.stderr"
sha256sum "$receipt"/*.mir "$receipt"/*.rt "$receipt"/*.txt >"$receipt/inputs.sha256"
phase=complete
