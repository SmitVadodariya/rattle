phase=source-capture-original-buffered-stream
dump() { $RUN_UNDER "$stage/wasmreader" "$1" "$stage/$2.mir" "$3" >"$receipt/$4.txt"; }
dump decl std 'std::io::shared_stream::Stream' Stream
dump decl std 'std::io::shared_stream::State' State
dump decl std 'std::sync::mutex::MutexGuard' MutexGuard
dump entry std 'std::fmt::printing::impl-Printer::finish' printer-finish
dump entry std 'std::fmt::printing::impl-Printer::pass_on' printer-pass-on
dump entry std 'std::fmt::printing::impl-Printer::print' printer-print
dump entry std 'std::io::shared_stream::impl-Stream::new' stream-new
dump entry std 'std::io::shared_stream::impl-Stream::enter' stream-enter
dump entry std 'std::io::shared_stream::impl-Stream::release' stream-release
dump entry std 'std::io::shared_stream::impl-Stream-2::write_all' stream-write-all
dump entry std 'std::io::shared_stream::impl-Stream-2::flush' stream-flush
dump entry std 'std::io::shared_stream::impl-Stream-2::split' stream-split
dump entry std 'std::io::shared_stream::impl-Stream-2::keep' stream-keep
dump entry std 'std::io::shared_stream::impl-Stream-2::write_pending' stream-write-pending
dump entry std 'std::io::shared_stream::impl-Stream-2::start_buffering' stream-start-buffering
dump entry std 'std::io::shared_stream::impl-Stream-2::stop_buffering' stream-stop-buffering
dump entry std 'std::rt::enter_main' enter-main
dump entry std 'std::rt::leave_main' leave-main
dump entry std 'std::sync::mutex::impl-Mutex-T::lock' mutex-lock
dump entry std 'std::sync::mutex::at_once::impl-Mutex-T::try_lock' mutex-try-lock
dump entry std 'std::sync::mutex::impl-DerefMut-for-MutexGuard-T::deref_mut' mutex-deref-mut
dump entry std 'std::sync::mutex::impl-Drop-for-MutexGuard-T::drop' mutex-drop-guard
$RUN_UNDER "$stage/wasmreader" index "$stage/std.mir" >"$receipt/std.symbols.tsv"
$RUN_UNDER "$stage/wasmreader" index "$stage/core.mir" >"$receipt/core.symbols.tsv"
sha256sum "$receipt"/*.txt >"$receipt/bodies.sha256"
phase=native-real-lifecycle-fixture
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=();mir_args=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object");mir_args+=("$stage/$n.mir");done
install -m 0444 "$K6/fixture.rt" build/capsule/streamfixture.rt
step "$compiler" "$stage" streamfixture mir "${native_args[@]}" build/capsule/streamfixture.rt >"$receipt/fixture.mir.log" 2>&1 || { cat "$receipt/fixture.mir.log" >&2; exit 1; }
step "$compiler" "$stage" streamfixture object --baseline "${native_args[@]}" build/capsule/streamfixture.rt >"$receipt/fixture.object.log" 2>&1 || { cat "$receipt/fixture.object.log" >&2; exit 1; }
step "$compiler" "$stage" streamfixture link --unproved "${native_objects[@]}" "$stage/streamfixture.object" >"$receipt/fixture.link.log" 2>&1 || { cat "$receipt/fixture.link.log" >&2; exit 1; }
install -m 0555 "$stage/streamfixture.link" "$stage/streamfixture"
# Keep the proven namespace and no network. Lift /dev/null only for the fixture's own stdin.
test "$(grep -Fc '</dev/null' "$repo/universal/tools/stage-three-cage.sh")" -eq 1
sed -e 's| </dev/null$||' "$repo/universal/tools/stage-three-cage.sh" >"$K6/pipe-cage.sh"
cp build/capsule/streamfixture.rt "$receipt/"
python3 - <<'PY'
from pathlib import Path
p=Path('build/capsule/streamfixture.rt')
s=p.read_text()
a=s.index('fn checkpoint');b=s.index('fn main')
assert s[a:b].count('std::io::read')==1
Path('build/capsule/streaminterpret.rt').write_text(s[:a]+'fn checkpoint(n:u8) { eprintln!("step {}",n); }\n'+s[b:])
PY
cp build/capsule/streaminterpret.rt "$receipt/"
step "$compiler" "$stage" streaminterpret mir "${native_args[@]}" build/capsule/streaminterpret.rt >"$receipt/fixture.interpret.mir.log" 2>&1 || { cat "$receipt/fixture.interpret.mir.log" >&2; exit 1; }
python3 "$K6/verify_native.py" "$receipt" "$K6/pipe-cage.sh" "$stage/streamfixture" "$compiler" "${mir_args[@]}"
phase=complete
