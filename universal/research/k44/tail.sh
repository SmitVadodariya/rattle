phase=scalar-source-witness
step_log(){ local label=$1;shift; step "$@" >"$receipt/$label.log" 2>&1 || { cat "$receipt/$label.log" >&2;return 1; }; }
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=();mir_args=()
for n in core os access global alloc heap std; do
 native_objects+=("build/capsule/$n.object");mir_args+=("$stage/$n.mir")
done
install -m 0444 "$K44/helper.rt" build/capsule/helper.rt
cp "$K44/helper.rt" "$receipt/helper.rt"
for f in interface codegen-interface mir; do step_log "helper-$f" "$compiler" "$stage" mixlib "$f" "${native_args[@]}" build/capsule/helper.rt; done
step_log helper-object "$compiler" "$stage" mixlib object --baseline "${native_args[@]}" build/capsule/helper.rt
cp "$stage/mixlib.mir" "$receipt/helper.mir"
cp "$stage/mixlib.interface" "$receipt/helper.interface"
cp "$stage/mixlib.codegen-interface" "$receipt/helper.codegen-interface"
export_typed() {
 local tag=$1 packet=$2 symbol=$3 rc=0
 timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" diagnostic-only "$packet" "$symbol" > "$receipt/$tag.debug.txt" 2> "$receipt/$tag.debug.stderr"
 timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" source-facts-only "$packet" "$symbol" > "$receipt/$tag.jsonl" 2> "$receipt/$tag.stderr" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$tag.status"
}
phase=helper-typed
export_typed helper "$stage/mixlib.mir" 'mixlib::mix'
dep=(--interface "$stage/mixlib.interface" --codegen-interface "$stage/mixlib.codegen-interface")
for mode in exact swapped wrong_high; do
 phase="$mode-compile"
 install -m 0644 "$K44/driver.rt" build/capsule/driver.rt
 case "$mode" in exact) expected=33;; swapped) expected=4;; wrong_high) expected=5;; esac
 python3 - "$mode" <<'PY'
import sys
from pathlib import Path
p=Path('build/capsule/driver.rt');s=p.read_text()
mode=sys.argv[1]
a='mixlib::mix(a as u8, b)';b='!= 2571u16'
assert s.count(a)==s.count(b)==1
if mode=='swapped':s=s.replace(a,'mixlib::mix(b as u8, a)',1)
elif mode=='wrong_high':s=s.replace(b,'!= 2572u16',1)
else:assert mode=='exact'
p.write_text(s)
PY
 cp build/capsule/driver.rt "$receipt/$mode.rt"
 step_log "$mode-mir" "$compiler" "$stage" listall mir "${native_args[@]}" "${dep[@]}" build/capsule/driver.rt
 step_log "$mode-object" "$compiler" "$stage" listall object --baseline "${native_args[@]}" "${dep[@]}" build/capsule/driver.rt
 step_log "$mode-link" "$compiler" "$stage" listall link --unproved "${native_objects[@]}" "$stage/mixlib.object" "$stage/listall.object"
 install -m 0555 "$stage/listall.link" "$stage/k44-all"
 cp "$stage/k44-all" "$receipt/$mode.native.elf"
 cp "$stage/listall.mir" "$receipt/$mode.mir"
 readelf -h "$stage/k44-all" > "$receipt/$mode.native.elf-header"
 phase="$mode-native"
 rc=0; (ulimit -f 2048; timeout --kill-after=8s 90s $RUN_UNDER "$stage/k44-all") > "$receipt/$mode.native.out" 2> "$receipt/$mode.native.err" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$mode.native.status"
 test "$rc" = "$expected"; test ! -s "$receipt/$mode.native.out"; test ! -s "$receipt/$mode.native.err"
 phase="$mode-interpreter"
 (ulimit -f 2048; timeout --kill-after=10s 180s $RUN_UNDER "$compiler" interpret --crate-name listall --output "$stage/k44-result.txt" "${mir_args[@]}" "$stage/mixlib.mir" "$stage/listall.mir") > "$receipt/$mode.interp.out" 2> "$receipt/$mode.interp.err"
 test ! -s "$receipt/$mode.interp.out"; test ! -s "$receipt/$mode.interp.err"
 cp "$stage/k44-result.txt" "$receipt/$mode.interp.status"
 grep -Fx "returned $expected" "$stage/k44-result.txt"
 phase="$mode-typed"
 export_typed "$mode" "$stage/listall.mir" 'listall::main'
done
cp "$K44/read.rt" "$receipt/reader.rt"
cp "$K44/driver.rt" "$receipt/driver.rt"
uname -smr > "$receipt/host.txt"
phase=validate-scalar-function-and-call-identity
python3 "$K44/gate.py" "$receipt"
( cd "$receipt"; sha256sum -- * ) > "$receipt/../k44.sums"
mv "$receipt/../k44.sums" "$receipt/SHA256SUMS"
phase=complete
