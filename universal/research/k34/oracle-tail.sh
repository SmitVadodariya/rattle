phase=original-full-input-domain
src=compiler/proving/proof-terms/tests/examples/invariants/variants/src/lib.rt
printf '%s  %s\n' 933b9d6e37d0a22f54e34a9a0d6b4802faea5e14d924bfe899b6d4bc1ea9b3ee "$src" | sha256sum -c
cp "$src" "$receipt/variants.rt"
step_log(){ local label=$1;shift; step "$@" >"$receipt/$label.log" 2>&1 || { cat "$receipt/$label.log" >&2;return 1; }; }
native_args=(--interface "$stage/core.interface" --codegen-interface "$stage/core.codegen-interface" --interface "$stage/std.interface" --codegen-interface "$stage/std.codegen-interface")
native_objects=();mir_args=()
for n in core os access global alloc heap std; do
  native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir")
done
for f in interface codegen-interface mir; do
 step_log "variants-$f" "$compiler" "$stage" variants "$f" "${native_args[@]}" "$src"
done
printf '%s  %s\n' f6d0a6215687017126c1dead5900644087e6ce2ac4060d48eb9a8c76408ba7e9 "$stage/variants.mir" | sha256sum -c
step_log variants-object "$compiler" "$stage" variants object --baseline "${native_args[@]}" "$src"
dep=(--interface "$stage/variants.interface" --codegen-interface "$stage/variants.codegen-interface")
for mode in exact wrong; do
 install -m 0644 "$K34/all.rt" build/capsule/all.rt
 expected=27
 if [[ "$mode" == wrong ]]; then
   python3 - <<'PY'
from pathlib import Path
p=Path('build/capsule/all.rt');s=p.read_text();assert s.count('Some(1) =>')==2
# Keep the None check valid. The second case really checks a Some input.
p.write_text(s.replace('Some(1) =>','Some(2) =>',2).replace('Some(2) =>','Some(1) =>',1))
PY
   expected=2
 fi
 cp build/capsule/all.rt "$receipt/$mode.rt"
 step_log "$mode-mir" "$compiler" "$stage" listall mir "${native_args[@]}" "${dep[@]}" build/capsule/all.rt
 step_log "$mode-object" "$compiler" "$stage" listall object --baseline "${native_args[@]}" "${dep[@]}" build/capsule/all.rt
 step_log "$mode-link" "$compiler" "$stage" listall link --unproved "${native_objects[@]}" "$stage/variants.object" "$stage/listall.object"
 install -m 0555 "$stage/listall.link" "$stage/k34-all"
 rc=0; (ulimit -f 1024; timeout --kill-after=8s 60s $RUN_UNDER "$stage/k34-all") > "$receipt/$mode.native.out" 2> "$receipt/$mode.native.err" || rc=$?
 test "$rc" = "$expected"; test ! -s "$receipt/$mode.native.out"; test ! -s "$receipt/$mode.native.err"
 (ulimit -f 2048; timeout --kill-after=10s 180s $RUN_UNDER "$compiler" interpret --crate-name listall --output "$stage/k34-result.txt" "${mir_args[@]}" "$stage/variants.mir" "$stage/listall.mir") > "$receipt/$mode.interp.out" 2> "$receipt/$mode.interp.err"
 test ! -s "$receipt/$mode.interp.out"; test ! -s "$receipt/$mode.interp.err"
 grep -Fx "returned $expected" "$stage/k34-result.txt"
 printf '%s\t%s\t%s\n' "$mode" "$rc" "$(cat "$stage/k34-result.txt")" | tee -a "$receipt/summary.tsv"
 cp "$stage/listall.mir" "$receipt/$mode-wrapper.mir"; sha256sum "$stage/k34-all" >> "$receipt/executable.sha256"
done
phase=complete
