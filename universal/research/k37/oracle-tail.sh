phase=two-call-exact-full-input-domain
uname -smr > "$receipt/host.txt"
src=compiler/proving/proof-terms/tests/examples/invariants/variants/src/lib.rt
printf '%s  %s\n' 933b9d6e37d0a22f54e34a9a0d6b4802faea5e14d924bfe899b6d4bc1ea9b3ee "$src" | sha256sum -c
python3 - "$src" build/capsule/variants-different-caller.rt <<'PY'
import sys
from pathlib import Path
original, target = map(Path, sys.argv[1:])
b = original.read_bytes()
pattern = b'    change(&mut byte);\n    byte\n'
assert b.count(pattern) == 1
target.write_bytes(b.replace(pattern, b'    change(&mut byte);\n    change(&mut byte);\n    byte\n'))
PY
src=build/capsule/variants-different-caller.rt
printf '%s  %s\n' 4656d2768f6c5ca38033e2bca36ba49f1b4cc44fefb1661833bb27b6d8214dbb "$src" | sha256sum -c
cp "$src" "$receipt/variants.rt"
step_log(){ local label=$1;shift; step "$@" >"$receipt/$label.log" 2>&1 || { cat "$receipt/$label.log" >&2;return 1; }; }
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=();mir_args=()
for n in core os access global alloc heap std; do
  native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir")
done
for f in interface codegen-interface mir; do
 step_log "variants-$f" "$compiler" "$stage" variants "$f" "${native_args[@]}" "$src"
done
printf '%s  %s\n' 1f61c580aea0ef950e5a54f957decb36c9c5d97922d5bb5f4d97b02495d254be "$stage/variants.mir" | sha256sum -c
cp "$stage/variants.mir" "$receipt/variants.mir"
phase=exact-dual-source-loan-solution
diag=(build/capsule/core.interface build/capsule/core.codegen-interface build/capsule/std.interface build/capsule/std.codegen-interface)
trace_status=0
timeout --kill-after=10s 120s $RUN_UNDER "$stage/wasmreader" original "${diag[@]}" "$src" "$stage/variants.mir" >"$receipt/dual-loans.jsonl" 2>"$receipt/dual-loans.stderr" || trace_status=$?
if [[ "$trace_status" == 0 ]] && [[ ! -s "$receipt/dual-loans.stderr" ]]; then
  python3 "$K37/check.py" "$receipt/dual-loans.jsonl" | tee "$receipt/dual-loans-verified.json" || trace_status=$?
else
  trace_status=1
  cat "$receipt/dual-loans.stderr" >&2
fi
printf '%s\n' "$trace_status" > "$receipt/dual-loans.status"
# The independent native oracle runs even if proof observations were incomplete.
step_log variants-object "$compiler" "$stage" variants object --baseline "${native_args[@]}" "$src"
dep=(--interface "$stage/variants.interface" --codegen-interface "$stage/variants.codegen-interface")
for mode in exact wrong; do
 install -m 0644 "$K37/all.rt" build/capsule/all.rt
 expected=27
 if [[ "$mode" == wrong ]]; then
   python3 - <<'PY'
from pathlib import Path
p=Path('build/capsule/all.rt');s=p.read_text();assert s.count('Some(1) =>')==2
# Keep the None check valid. The second case really checks a Some input.
p.write_text(s.replace('Some(1) =>', 'Some(2) =>', 2).replace('Some(2) =>', 'Some(1) =>', 1))
PY
   expected=2
 fi
 cp build/capsule/all.rt "$receipt/$mode.rt"
 step_log "$mode-mir" "$compiler" "$stage" listall mir "${native_args[@]}" "${dep[@]}" build/capsule/all.rt
 step_log "$mode-object" "$compiler" "$stage" listall object --baseline "${native_args[@]}" "${dep[@]}" build/capsule/all.rt
 step_log "$mode-link" "$compiler" "$stage" listall link --unproved "${native_objects[@]}" "$stage/variants.object" "$stage/listall.object"
 install -m 0555 "$stage/listall.link" "$stage/k37-all"
 cp "$stage/k37-all" "$receipt/$mode.native.elf"
 readelf -h "$stage/k37-all" > "$receipt/$mode.native.elf-header"
 rc=0; (ulimit -f 1024; timeout --kill-after=8s 60s $RUN_UNDER "$stage/k37-all") > "$receipt/$mode.native.out" 2> "$receipt/$mode.native.err" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$mode.native.status"
 test "$rc" = "$expected"; test ! -s "$receipt/$mode.native.out"; test ! -s "$receipt/$mode.native.err"
 (ulimit -f 2048; timeout --kill-after=10s 180s $RUN_UNDER "$compiler" interpret --crate-name listall --output "$stage/k37-result.txt" "${mir_args[@]}" "$stage/variants.mir" "$stage/listall.mir") > "$receipt/$mode.interp.out" 2> "$receipt/$mode.interp.err"
 test ! -s "$receipt/$mode.interp.out"; test ! -s "$receipt/$mode.interp.err"
 cp "$stage/k37-result.txt" "$receipt/$mode.interp.status"
 grep -Fx "returned $expected" "$stage/k37-result.txt"
 printf '%s\t%s\t%s\n' "$mode" "$rc" "$(cat "$stage/k37-result.txt")" | tee -a "$receipt/summary.tsv"
 cp "$stage/listall.mir" "$receipt/$mode-wrapper.mir"; sha256sum "$stage/k37-all" >> "$receipt/executable.sha256"
done
sha256sum "$receipt"/variants.rt "$receipt"/variants.mir "$receipt"/dual-loans.jsonl "$receipt"/*wrapper.mir >"$receipt/inputs.sha256"
test "$trace_status" = 0
phase=complete
