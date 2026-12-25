phase=signed-source-witness
step_log(){ local label=$1;shift; step "$@" >"$receipt/$label.log" 2>&1 || { cat "$receipt/$label.log" >&2;return 1; }; }
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=();mir_args=()
for n in core os access global alloc heap std; do
 native_objects+=("build/capsule/$n.object");mir_args+=("$stage/$n.mir")
done
install -m 0444 "$K50/helper.rt" build/capsule/helper.rt
cp "$K50/helper.rt" "$receipt/helper.rt"
for f in interface codegen-interface mir; do step_log "helper-$f" "$compiler" "$stage" recfold "$f" "${native_args[@]}" build/capsule/helper.rt; done
step_log helper-object "$compiler" "$stage" recfold object --baseline "${native_args[@]}" build/capsule/helper.rt
cp "$stage/recfold.mir" "$receipt/helper.mir"
cp "$stage/recfold.interface" "$receipt/helper.interface"
cp "$stage/recfold.codegen-interface" "$receipt/helper.codegen-interface"
export_typed() {
 local tag=$1 packet=$2 symbol=$3 rc=0
 timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" diagnostic-only "$packet" "$symbol" > "$receipt/$tag.debug.txt" 2> "$receipt/$tag.debug.stderr"
 timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" source-facts-only "$packet" "$symbol" > "$receipt/$tag.jsonl" 2> "$receipt/$tag.stderr" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$tag.status"
}
phase=helper-typed
export_typed helper "$stage/recfold.mir" 'recfold::sum'
dep=(--interface "$stage/recfold.interface" --codegen-interface "$stage/recfold.codegen-interface")
for mode in exact wrong_first wrong_tail overflow_max overflow_inner; do
 phase="$mode-compile"
 install -m 0644 "$K50/driver.rt" build/capsule/driver.rt
 case "$mode" in exact) expected=61;; wrong_first) expected=4;; wrong_tail) expected=8;; *) expected=fault;; esac
 python3 - "$mode" <<'PY'
import sys
from pathlib import Path
p=Path('build/capsule/driver.rt');s=p.read_text()
mode=sys.argv[1]
a='recfold::sum(n as u8, 0u16)';b='!= 110u16'
assert s.count(a)==s.count(b)==1
if mode=='wrong_first':s=s.replace(a,'recfold::sum(n as u8, 1u16)',1)
elif mode=='wrong_tail':s=s.replace(b,'!= 111u16',1)
elif mode in ('overflow_max','overflow_inner'):
 a,b={'overflow_max':(255,32896),'overflow_inner':(2,65535)}[mode]
 s=f'fn main() -> u8 {{ let v = recfold::sum({a}u8, {b}u16); if v == 0u16 {{ 41 }} else {{ 43 }} }}\n'
else:assert mode=='exact'
p.write_text(s)
PY
 cp build/capsule/driver.rt "$receipt/$mode.rt"
 step_log "$mode-mir" "$compiler" "$stage" listall mir "${native_args[@]}" "${dep[@]}" build/capsule/driver.rt
 step_log "$mode-object" "$compiler" "$stage" listall object --baseline "${native_args[@]}" "${dep[@]}" build/capsule/driver.rt
 step_log "$mode-link" "$compiler" "$stage" listall link --unproved "${native_objects[@]}" "$stage/recfold.object" "$stage/listall.object"
 install -m 0555 "$stage/listall.link" "$stage/k50-all"
 cp "$stage/k50-all" "$receipt/$mode.native.elf"
 cp "$stage/listall.mir" "$receipt/$mode.mir"
 readelf -h "$stage/k50-all" > "$receipt/$mode.native.elf-header"
 phase="$mode-native"
 rc=0; ir=0; (ulimit -f 2048; timeout --kill-after=8s 90s $RUN_UNDER "$stage/k50-all") > "$receipt/$mode.native.out" 2> "$receipt/$mode.native.err" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$mode.native.status"
 if [[ "$expected" != fault ]]; then test "$rc" = "$expected"; test ! -s "$receipt/$mode.native.out"; test ! -s "$receipt/$mode.native.err"; else test "$rc" != 124 && test "$rc" != 137; fi
 phase="$mode-interpreter"
 (ulimit -f 2048; timeout --kill-after=10s 180s $RUN_UNDER "$compiler" interpret --crate-name listall --output "$stage/k50-result.txt" "${mir_args[@]}" "$stage/recfold.mir" "$stage/listall.mir") > "$receipt/$mode.interp.out" 2> "$receipt/$mode.interp.err" || ir=$?
 printf '%s\n' "$ir" > "$receipt/$mode.interp-process.status"
 if [[ "$expected" != fault ]]; then test "$ir" = 0; test ! -s "$receipt/$mode.interp.out"; test ! -s "$receipt/$mode.interp.err"; else test "$ir" != 124 && test "$ir" != 137; fi
 cp "$stage/k50-result.txt" "$receipt/$mode.interp.status"
 if [[ "$expected" != fault ]]; then grep -Fx "returned $expected" "$stage/k50-result.txt"; else grep -Fx "faulted: Overflow" "$stage/k50-result.txt"; fi
 phase="$mode-typed"
 export_typed "$mode" "$stage/listall.mir" 'listall::main'
done
cp "$K50/read.rt" "$receipt/reader.rt"
cp "$K50/driver.rt" "$receipt/driver.rt"
uname -smr > "$receipt/host.txt"
phase=validate-scalar-function-and-call-identity
python3 "$K50/gate.py" "$receipt"
( cd "$receipt"; sha256sum -- * ) > "$receipt/../k50.sums"
mv "$receipt/../k50.sums" "$receipt/SHA256SUMS"
phase=complete
