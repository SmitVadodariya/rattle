phase=acyclic-helper-source-witness
step_log(){ local label=$1;shift; step "$@" >"$receipt/$label.log" 2>&1 || { cat "$receipt/$label.log" >&2;return 1; }; }
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=();mir_args=()
for n in core os access global alloc heap std; do
 native_objects+=("build/capsule/$n.object");mir_args+=("$stage/$n.mir")
done
export_typed() {
 local tag=$1 packet=$2 symbol=$3 rc=0
 timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" diagnostic-only "$packet" "$symbol" > "$receipt/$tag.debug.txt" 2> "$receipt/$tag.debug.stderr"
 timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" source-facts-only "$packet" "$symbol" > "$receipt/$tag.jsonl" 2> "$receipt/$tag.stderr" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$tag.status"
}
install -m 0444 "$K48/leaf.rt" build/capsule/helper.rt
cp "$K48/leaf.rt" "$receipt/leaf.rt"
# Independently recompile K44's unchanged source; admit precisely the archived original.
printf '%s  %s\n' 96929305d8276b7d37c262a68e10cc2239a4e4d646e38b781c931681708cf6f2 build/capsule/helper.rt | sha256sum -c
for f in interface codegen-interface mir; do step_log "leaf-$f" "$compiler" "$stage" mixlib "$f" "${native_args[@]}" build/capsule/helper.rt; done
step_log leaf-object "$compiler" "$stage" mixlib object --baseline "${native_args[@]}" build/capsule/helper.rt
printf '%s  %s\n' 6e72ccde319f42a812dcb89cce05bd9a2d9897b64fe907a1796fb981928035ba "$stage/mixlib.mir" | sha256sum -c
cp "$stage/mixlib.mir" "$receipt/leaf.mir"
cp "$stage/mixlib.interface" "$receipt/leaf.interface"
cp "$stage/mixlib.codegen-interface" "$receipt/leaf.codegen-interface"
export_typed leaf "$stage/mixlib.mir" 'mixlib::mix'
printf '%s  %s\n' aa7013cb16ff95f9f6326a0716d2d803460d7f24c7f32934bd4209a2d21b48cf "$receipt/leaf.jsonl" | sha256sum -c
dep=(--interface "$stage/mixlib.interface" --codegen-interface "$stage/mixlib.codegen-interface")
phase=compile-new-bridge
install -m 0444 "$K48/bridge.rt" build/capsule/bridge.rt
cp "$K48/bridge.rt" "$receipt/bridge.rt"
for f in interface codegen-interface mir; do step_log "bridge-$f" "$compiler" "$stage" route "$f" "${native_args[@]}" "${dep[@]}" build/capsule/bridge.rt; done
step_log bridge-object "$compiler" "$stage" route object --baseline "${native_args[@]}" "${dep[@]}" build/capsule/bridge.rt
cp "$stage/route.mir" "$receipt/bridge.mir"
cp "$stage/route.interface" "$receipt/bridge.interface"
cp "$stage/route.codegen-interface" "$receipt/bridge.codegen-interface"
export_typed bridge "$stage/route.mir" 'route::adjust'
dep+=(--interface "$stage/route.interface" --codegen-interface "$stage/route.codegen-interface")
for mode in exact wrong_route wrong_tail cast_fault leaf_overflow bridge_overflow; do
 phase="$mode-compile"
 install -m 0644 "$K48/driver.rt" build/capsule/driver.rt
 case "$mode" in exact) expected=51;; wrong_route) expected=4;; wrong_tail) expected=5;; *) expected=fault;; esac
 python3 - "$mode" <<'PY'
from pathlib import Path
import sys
p=Path('build/capsule/driver.rt');s=p.read_text();mode=sys.argv[1]
a='route::adjust(a as i8, b)';b='!= -2575i16';assert s.count(a)==s.count(b)==1
if mode=='wrong_route':s=s.replace(a,'route::adjust(0i8, b)',1)
elif mode=='wrong_tail':s=s.replace(b,'!= -2574i16',1)
elif mode in ('cast_fault','leaf_overflow','bridge_overflow'):
 x,y={'cast_fault':(1,7000),'leaf_overflow':(1,14000),'bridge_overflow':(127,6477)}[mode]
 s=f'fn main() -> u8 {{ let v = route::adjust({x}i8, {y}u16); if v == 0i16 {{ 41 }} else {{ 43 }} }}\n'
else:assert mode=='exact'
p.write_text(s)
PY
 cp build/capsule/driver.rt "$receipt/$mode.rt"
 step_log "$mode-mir" "$compiler" "$stage" listall mir "${native_args[@]}" "${dep[@]}" build/capsule/driver.rt
 step_log "$mode-object" "$compiler" "$stage" listall object --baseline "${native_args[@]}" "${dep[@]}" build/capsule/driver.rt
 step_log "$mode-link" "$compiler" "$stage" listall link --unproved "${native_objects[@]}" "$stage/mixlib.object" "$stage/route.object" "$stage/listall.object"
 install -m 0555 "$stage/listall.link" "$stage/k48-all"
 cp "$stage/k48-all" "$receipt/$mode.native.elf"
 cp "$stage/listall.mir" "$receipt/$mode.mir"
 readelf -h "$stage/k48-all" > "$receipt/$mode.native.elf-header"
 phase="$mode-native"
 rc=0; (ulimit -f 2048; timeout --kill-after=8s 90s $RUN_UNDER "$stage/k48-all") > "$receipt/$mode.native.out" 2> "$receipt/$mode.native.err" || rc=$?
 printf '%s\n' "$rc" > "$receipt/$mode.native.status"
 if [[ "$expected" != fault ]]; then test "$rc" = "$expected"; test ! -s "$receipt/$mode.native.out"; test ! -s "$receipt/$mode.native.err"; else test "$rc" != 124; test "$rc" != 137; fi
 phase="$mode-interpreter"
 ir=0; (ulimit -f 2048; timeout --kill-after=10s 180s $RUN_UNDER "$compiler" interpret --crate-name listall --output "$stage/k48-result.txt" "${mir_args[@]}" "$stage/mixlib.mir" "$stage/route.mir" "$stage/listall.mir") > "$receipt/$mode.interp.out" 2> "$receipt/$mode.interp.err" || ir=$?
 printf '%s\n' "$ir" > "$receipt/$mode.interp-process.status"
 if [[ "$expected" != fault ]]; then test "$ir" = 0; test ! -s "$receipt/$mode.interp.out"; test ! -s "$receipt/$mode.interp.err"; else test "$ir" != 124; test "$ir" != 137; fi
 cp "$stage/k48-result.txt" "$receipt/$mode.interp.status"
 if [[ "$expected" != fault ]]; then grep -Fx "returned $expected" "$stage/k48-result.txt"; else case "$mode" in cast_fault) grep -Fx "faulted: LossyCast" "$stage/k48-result.txt";; *) grep -Fx "faulted: Overflow" "$stage/k48-result.txt";; esac; fi
 phase="$mode-typed"
 export_typed "$mode" "$stage/listall.mir" 'listall::main'
done
cp "$K48/read.rt" "$receipt/reader.rt";cp "$K48/driver.rt" "$receipt/driver.rt";uname -smr > "$receipt/host.txt"
phase=validate-actual-three-function-graph
python3 "$K48/gate.py" "$receipt"
( cd "$receipt"; sha256sum -- * ) > "$receipt/../k48.sums"
mv "$receipt/../k48.sums" "$receipt/SHA256SUMS"
phase=complete
