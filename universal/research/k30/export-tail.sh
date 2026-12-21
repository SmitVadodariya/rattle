phase=unchanged-upstream-variants
src=compiler/proving/proof-terms/tests/examples/invariants/variants/src/lib.rt
printf '%s  %s\n' 933b9d6e37d0a22f54e34a9a0d6b4802faea5e14d924bfe899b6d4bc1ea9b3ee "$src" | sha256sum -c
install -m 0444 "$src" "$receipt/original-variants.rt"
step_log(){ local label=$1;shift; step "$@" >"$receipt/$label.log" 2>&1 || { cat "$receipt/$label.log" >&2;return 1; }; }
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface
             --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
diag=(build/capsule/core.interface build/capsule/core.codegen-interface
      build/capsule/std.interface build/capsule/std.codegen-interface)
native_objects=(); mir_args=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir"); done
for f in interface codegen-interface mir; do
 step_log "variants-$f" "$compiler" "$stage" variants "$f" "${native_args[@]}" "$src"
done
step_log variants-object "$compiler" "$stage" variants object --baseline "${native_args[@]}" "$src"
install -m 0444 "$stage/variants.mir" "$receipt/variants.mir"
install -m 0444 "$stage/variants.interface" "$receipt/variants.interface"
observe() {
 local mode=$1 path=$2 mir=$3
 if ! timeout --kill-after=10s 120s $RUN_UNDER "$stage/wasmreader" "$mode" "${diag[@]}" "$path" "$mir" \
    > "$receipt/$mode.jsonl.part" 2> "$receipt/$mode.stderr"; then
    cat "$receipt/$mode.stderr" >&2
    cat "$receipt/$mode.jsonl.part"
    return 1
 fi
 test ! -s "$receipt/$mode.stderr"
 mv "$receipt/$mode.jsonl.part" "$receipt/$mode.jsonl"
}
phase=official-source-solver
observe original "$src" "$stage/variants.mir"
phase=reject-different-real-packed-bodies
python3 - "$src" build/capsule/variants-different-callee.rt build/capsule/variants-different-caller.rt <<'PY'
from pathlib import Path
import sys
source,newcallee,newcaller=map(Path,sys.argv[1:])
b=source.read_bytes()
a=b'    *byte = Some(1);\n'
c=b'    change(&mut byte);\n    byte\n'
assert b.count(a)==b.count(c)==1
newcallee.write_bytes(b.replace(a,b'    *byte = Some(2);\n'))
newcaller.write_bytes(b.replace(c,b'    change(&mut byte);\n    change(&mut byte);\n    byte\n'))
PY
reject() {
 local label=$1 mode=$2 source=$3 mir=$4 detail=$5
 if timeout --kill-after=10s 120s $RUN_UNDER "$stage/wasmreader" "$mode" "${diag[@]}" "$source" "$mir" \
       > "$receipt/$label.jsonl.part" 2> "$receipt/$label.rejection"; then
   echo "bad edge or target admitted"; exit 1
 fi
 grep -Fx "$detail" "$receipt/$label.rejection"
 ! grep -q '"target_borrow_authorized":true' "$receipt/$label.jsonl.part"
}
for v in caller callee; do
  same="build/capsule/variants-different-$v.rt"
  step_log "mismatch-$v-mir" "$compiler" "$stage" variants mir "${native_args[@]}" "$same"
  install -m 0444 "$stage/variants.mir" "$receipt/mismatch-$v.mir"
  install -m 0444 "$same" "$receipt/mismatch-$v.rt"
  reject "mismatch-$v" packed-mismatch "$src" "$stage/variants.mir" 'official checked/packed bytes differ'
done
phase=refuse-authentic-multiple-emissions
# This source really compiles and really emits two calls; no positive source
# receipt is issued when same-item shape differs even if its MIR is authentic.
install -m 0444 "$receipt/mismatch-caller.mir" "$stage/variants.mir"
reject duplicate-authentic original build/capsule/variants-different-caller.rt "$stage/variants.mir" 'not one closed packed direct call'
cp "$receipt/duplicate-authentic.jsonl.part" "$receipt/duplicate-authentic-trace.txt"
phase=reject-native-layout-as-wasm-authority
install -m 0444 "$receipt/variants.mir" "$stage/variants.mir"
reject wrong-target foreign-target "$src" "$stage/variants.mir" 'no official layout authority for requested target'
! grep -q 'native-evidence-only' "$receipt/wrong-target.jsonl.part"
phase=analogous-overlap-refusal
python3 - "$src" build/capsule/variants-conflict.rt <<'PY'
from pathlib import Path
import sys
a,b=map(Path,sys.argv[1:])
s=a.read_bytes()
before=b'    change(&mut byte);\n    byte\n'
after=b'    let held = &byte;\n    change(&mut byte);\n    *held\n'
assert s.count(before)==1
b.write_bytes(s.replace(before,after))
PY
install -m 0444 build/capsule/variants-conflict.rt "$receipt/negative-overlap.rt"
observe conflict build/capsule/variants-conflict.rt "$stage/variants.mir"
phase=actual-source-metadata-ambiguity
install -m 0444 "$K30/metadata.rt" build/capsule/borrowmeta.rt
install -m 0444 "$K30/metadata.rt" "$receipt/"
step_log metadata-mir "$compiler" "$stage" borrowmeta mir "${native_args[@]}" build/capsule/borrowmeta.rt
install -m 0444 "$stage/borrowmeta.mir" "$receipt/borrowmeta.mir"
observe metadata build/capsule/borrowmeta.rt "$stage/borrowmeta.mir"
phase=separate-native-and-interpreter-observation
install -m 0444 "$K30/observe-native.rt" build/capsule/observe-native.rt
install -m 0444 "$K30/observe-native.rt" "$receipt/"
dep=(--interface "$stage/variants.interface" --codegen-interface "$stage/variants.codegen-interface")
step_log obs-mir "$compiler" "$stage" observe mir "${native_args[@]}" "${dep[@]}" build/capsule/observe-native.rt
step_log obs-object "$compiler" "$stage" observe object --baseline "${native_args[@]}" "${dep[@]}" build/capsule/observe-native.rt
step_log obs-link "$compiler" "$stage" observe link --unproved "${native_objects[@]}" "$stage/variants.object" "$stage/observe.object"
install -m 0555 "$stage/observe.link" "$stage/k30-obs"
install -m 0444 "$stage/observe.mir" "$receipt/observe.mir"
readelf -h "$stage/k30-obs" > "$receipt/native-elf.txt"
sha256sum "$stage/k30-obs" > "$receipt/native-elf.sha256"
rc=0
(ulimit -f 100; $RUN_UNDER "$stage/k30-obs") > "$receipt/native.stdout" 2> "$receipt/native.stderr" || rc=$?
printf '%s\n' "$rc" > "$receipt/native.status"
test "$rc" = 27
test ! -s "$receipt/native.stdout"
test ! -s "$receipt/native.stderr"
(ulimit -f 2048; timeout --kill-after=10s 90s $RUN_UNDER "$compiler" interpret --crate-name observe --output "$stage/k30-result.txt" "${mir_args[@]}" "$stage/variants.mir" "$stage/observe.mir") > "$receipt/interpreter.stdout" 2> "$receipt/interpreter.stderr"
cp "$stage/k30-result.txt" "$receipt/interpreter.status"
grep -Fx 'returned 27' "$receipt/interpreter.status"
test ! -s "$receipt/interpreter.stdout"
test ! -s "$receipt/interpreter.stderr"
install -m 0444 "$K30/borrow-observer.rt" "$receipt/"
sha256sum "$compiler" "$RUNNER_TEMP/stage5-accepted.zip" > "$receipt/compiler.sha256"
sha256sum "$receipt"/*.mir "$receipt"/*.rt "$receipt"/*.jsonl > "$receipt/capture.sha256"
python3 "$K30/verify-receipt.py" "$receipt" | tee "$receipt/verified-result.json"
cat "$receipt"/*.jsonl
phase=complete
