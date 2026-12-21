phase=exact-source-dispatch-and-raw-write
dump() { $RUN_UNDER "$stage/wasmreader" "$1" "$stage/$2.mir" "$3" >"$receipt/$4.txt"; }
dump decl std 'std::fmt::numbers::impl-Display-for-u32' u32-Display-impl
dump entry std 'std::fmt::numbers::impl-Display-for-u32::fmt' u32-Display-fmt
dump entry std 'std::fmt::numbers::impl-Display-for-u32::fmt_to' u32-Display-fmt_to
dump entry std 'std::io::start_for' original-start-for
dump entry core 'core::slice::impl-RefSlice-a-T::as_ptr' original-slice-as-ptr
dump entry core 'core::slice::impl-RefSlice-a-T-3::len' original-slice-len
dump entry core 'core::slice::impl-RefSlice-a-T::split_at' original-slice-split-at
dump entry std 'std::fmt::integer::show' integer-show
dump entry std 'std::fmt::printing::impl-Printer-2::display' Printer-display
dump entry std 'std::io::shared_stream::write_directly' original-write-directly
dump entry std 'std::io::shared_stream::write_once' original-write-once
dump entry std 'std::io::write' original-io-write
dump entry std 'std::io::decode' original-io-decode
dump entry std 'std::os::linux::write' original-linux-write
$RUN_UNDER "$stage/wasmreader" index "$stage/std.mir" >"$receipt/std.symbols.tsv"
$RUN_UNDER "$stage/wasmreader" entry build/capsule/scalar040.mir 'scalar040::main' >"$receipt/original040.txt"
phase=compile-control-and-real-source-formatter
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=(); mir_args=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir"); done
for fixture in formatsample iofixture; do
 install -m 0444 "$K6/$fixture.rt" "build/capsule/$fixture.rt"
 step "$compiler" "$stage" "$fixture" mir "${native_args[@]}" "build/capsule/$fixture.rt" >"$receipt/$fixture.mir.log" 2>&1 || { cat "$receipt/$fixture.mir.log" >&2; exit 1; }
 step "$compiler" "$stage" "$fixture" object --baseline "${native_args[@]}" "build/capsule/$fixture.rt" >"$receipt/$fixture.object.log" 2>&1 || { cat "$receipt/$fixture.object.log" >&2; exit 1; }
 step "$compiler" "$stage" "$fixture" link --unproved "${native_objects[@]}" "$stage/$fixture.object" >"$receipt/$fixture.link.log" 2>&1 || { cat "$receipt/$fixture.link.log" >&2; exit 1; }
 check_file "$stage/$fixture.mir"; check_file "$stage/$fixture.link"
 install -m 0555 "$stage/$fixture.link" "$stage/$fixture"
 cp "$K6/$fixture.rt" "$receipt/"
done
dump entry formatsample 'formatsample::emit' formatsample-emit
phase=formatter-differential
(ulimit -f 512; $RUN_UNDER "$stage/formatsample") >"$receipt/formatter-native.txt" 2>"$receipt/formatter-native.stderr"
(ulimit -f 512; timeout --kill-after=10s 100s $RUN_UNDER "$compiler" interpret --crate-name formatsample --output "$stage/formatsample.result" "${mir_args[@]}" "$stage/formatsample.mir") >"$receipt/formatter-interpreted.txt" 2>"$receipt/formatter-interpreted.stderr"
grep -Fx 'returned 0' "$stage/formatsample.result"
test ! -s "$receipt/formatter-native.stderr" && test ! -s "$receipt/formatter-interpreted.stderr"
cp "$K6/expected-formatsample.txt" "$receipt/"
cmp "$receipt/formatter-native.txt" "$receipt/formatter-interpreted.txt"
cmp "$receipt/formatter-native.txt" "$receipt/expected-formatsample.txt"
phase=real-devices-native-and-interpreter
python3 "$K6/native.py" "$receipt" "$repo/universal/tools/stage-three-cage.sh" "$stage/iofixture" "$compiler" "${mir_args[@]}"
phase=complete
