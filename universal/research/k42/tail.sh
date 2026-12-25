phase=verify-pinned-lent-library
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
phase=compile-admitted-lent-library
step_log variants-object "$compiler" "$stage" variants object --baseline "${native_args[@]}" "$src"
dep=(--interface "$stage/variants.interface" --codegen-interface "$stage/variants.codegen-interface")
for mode in exact wrong_loop wrong_tail; do
 phase="$mode-compile"
 install -m 0644 "$K42/case.rt" build/capsule/all.rt
 case "$mode" in exact) expected=29;; wrong_loop) expected=4;; wrong_tail) expected=7;; esac
 python3 - "$mode" <<'PY'
import sys
from pathlib import Path
p=Path('build/capsule/all.rt');s=p.read_text()
needle='Some(1) =>'
assert s.count(needle)==3
mode=sys.argv[1]
if mode=='wrong_loop':s=s.replace(needle,'Some(2) =>',1)
elif mode=='wrong_tail':
 a,b=s.rsplit(needle,1);s=a+'Some(2) =>'+b
else:assert mode=='exact'
p.write_text(s)
PY
 cp build/capsule/all.rt "$receipt/$mode.rt"
 step_log "$mode-mir" "$compiler" "$stage" listall mir "${native_args[@]}" "${dep[@]}" build/capsule/all.rt
 step_log "$mode-object" "$compiler" "$stage" listall object --baseline "${native_args[@]}" "${dep[@]}" build/capsule/all.rt
 step_log "$mode-link" "$compiler" "$stage" listall link --unproved "${native_objects[@]}" "$stage/variants.object" "$stage/listall.object"
 install -m 0555 "$stage/listall.link" "$stage/k42-all"
 cp "$stage/k42-all" "$receipt/$mode.native.elf"
 cp "$stage/listall.mir" "$receipt/$mode-wrapper.mir"
 readelf -h "$stage/k42-all" > "$receipt/$mode.native.elf-header"
 phase="$mode-native"
 rc=0; (ulimit -f 2048; timeout --kill-after=8s 60s $RUN_UNDER "$stage/k42-all") > "$receipt/$mode.native.out" 2> "$receipt/$mode.native.err" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$mode.native.status"
 test "$rc" = "$expected"; test ! -s "$receipt/$mode.native.out"; test ! -s "$receipt/$mode.native.err"
 phase="$mode-interpreter"
 (ulimit -f 2048; timeout --kill-after=10s 180s $RUN_UNDER "$compiler" interpret --crate-name listall --output "$stage/k42-result.txt" "${mir_args[@]}" "$stage/variants.mir" "$stage/listall.mir") > "$receipt/$mode.interp.out" 2> "$receipt/$mode.interp.err"
 test ! -s "$receipt/$mode.interp.out"; test ! -s "$receipt/$mode.interp.err"
 cp "$stage/k42-result.txt" "$receipt/$mode.interp.status"
 grep -Fx "returned $expected" "$stage/k42-result.txt"
 phase="$mode-typed-export"
 timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" diagnostic-only "$stage/listall.mir" 'listall::main' > "$receipt/$mode.debug.txt" 2> "$receipt/$mode.debug.stderr"
 rc=0
 timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" source-facts-only "$stage/listall.mir" 'listall::main' > "$receipt/$mode.jsonl" 2> "$receipt/$mode.stderr" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$mode.status"
done
cp "$K42/read.rt" "$receipt/reader.rt"
cp "$K42/case.rt" "$receipt/case.rt"
uname -smr > "$receipt/host.txt"
phase=validate-independent-source-oracle
python3 "$K42/gate.py" "$receipt"
( cd "$receipt"; sha256sum -- * ) > "$receipt/../k42.sums"
mv "$receipt/../k42.sums" "$receipt/SHA256SUMS"
phase=complete
