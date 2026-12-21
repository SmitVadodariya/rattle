phase=unchanged-copy-call-closures
native_args=(--interface build/capsule/core.interface --codegen-interface build/capsule/core.codegen-interface --interface build/capsule/std.interface --codegen-interface build/capsule/std.codegen-interface)
native_objects=(); mir_args=()
for n in core os access global alloc heap std; do native_objects+=("build/capsule/$n.object"); mir_args+=("$stage/$n.mir"); done
step_log() { local log=$1;shift; step "$@" >"$receipt/$log.log" 2>&1 || { cat "$receipt/$log.log" >&2; return 1; }; }
capture() {
  local out=$1 mir=$2 sym=$3
  $RUN_UNDER "$stage/wasmreader" wasm32-wasi-preview1 "$stage/$mir" "$sym" >"$receipt/$out.jsonl.part" 2>"$receipt/$out.stderr" ||
    { cat "$receipt/$out.stderr" >&2; return 1; }
  test ! -s "$receipt/$out.stderr"
  mv "$receipt/$out.jsonl.part" "$receipt/$out.jsonl"
}
status() {
  local case=$1 tag=$2 expected=$3
  shift 3
  install -m 0555 "$stage/$tag.link" "$stage/k27-$case"
  readelf -h "$stage/k27-$case" >"$receipt/$case-native-elf.txt"
  sha256sum "$stage/k27-$case" >"$receipt/$case-native-elf.sha256"
  local rc=0
  (ulimit -f 100; $RUN_UNDER "$stage/k27-$case") >"$receipt/$case-native.stdout" 2>"$receipt/$case-native.stderr" || rc=$?
  printf '%s\n' "$rc" >"$receipt/$case-native.status"
  test "$rc" = "$expected" && test ! -s "$receipt/$case-native.stdout" && test ! -s "$receipt/$case-native.stderr"
  (ulimit -f 2048; timeout --kill-after=10s 90s $RUN_UNDER "$compiler" interpret --crate-name "$tag" --output "$stage/k27-$case-result.txt" "${mir_args[@]}" "$@") >"$receipt/$case-interpreter.stdout" 2>"$receipt/$case-interpreter.stderr"
  install -m 0444 "$stage/k27-$case-result.txt" "$receipt/$case-interpreter.status"
  grep -Fx "returned $expected" "$receipt/$case-interpreter.status"
  test ! -s "$receipt/$case-interpreter.stdout" && test ! -s "$receipt/$case-interpreter.stderr"
}
original=tests/programs/allowing/frugal/src/main.rt
printf "%s  %s\n" d3c135fd4a227992083120d5d32a0135b7c48c92b9e444c215fe2256db945f30 "$original" | sha256sum -c
python3 - "$original" build/capsule/frugal-mutant.rt <<'PY'
from pathlib import Path
import sys
a,b=map(Path,sys.argv[1:])
s=a.read_bytes();assert s.count(b'half(84)')==1
b.write_bytes(s.replace(b'half(84)',b'half(80)'))
PY
for v in original mutant; do
  phase="frugal-$v-real-compiler"
  source=$original;num=42
  if [[ $v == mutant ]]; then source=build/capsule/frugal-mutant.rt;num=40;fi
  install -m 0444 "$source" "$receipt/frugal-$v.rt"
  step_log "frugal-$v-mir" "$compiler" "$stage" frugal mir "${native_args[@]}" "$source"
  step_log "frugal-$v-object" "$compiler" "$stage" frugal object --baseline "${native_args[@]}" "$source"
  step_log "frugal-$v-link" "$compiler" "$stage" frugal link --unproved "${native_objects[@]}" "$stage/frugal.object"
  install -m 0444 "$stage/frugal.mir" "$receipt/frugal-$v.mir"
  status "frugal-$v" frugal "$num" "$stage/frugal.mir"
  capture "frugal-$v-main" frugal.mir frugal::main
  capture "frugal-$v-half" frugal.mir frugal::half
done
phase=unchanged-cross-crate-levels
source=tests/programs/levels/inherits/src/lib.rt
main=tests/programs/levels/app/src/main.rt
printf "%s  %s\n" e8c4af790d1322cd5ffc0edd4bbb20e95a3a5355591750d11913d42a0d1bc281 "$source" 450360dfea16968d0d2a8869be29e7be8611021db1a71a86709cc2e267b4fda5 "$main" | sha256sum -c
install -m 0444 "$source" "$receipt/levels-inherits.rt"
install -m 0444 "$main" "$receipt/levels-app.rt"
for f in interface codegen-interface mir; do
  step_log "levels-inherits-$f" "$compiler" "$stage" inherits "$f" "${native_args[@]}" "$source"
done
step_log levels-inherits-object "$compiler" "$stage" inherits object --baseline "${native_args[@]}" "$source"
app_import=(--interface "$stage/inherits.interface" --codegen-interface "$stage/inherits.codegen-interface")
step_log levels-app-mir "$compiler" "$stage" level_app mir "${native_args[@]}" "${app_import[@]}" "$main"
step_log levels-app-object "$compiler" "$stage" level_app object --baseline "${native_args[@]}" "${app_import[@]}" "$main"
step_log levels-app-link "$compiler" "$stage" level_app link --unproved "${native_objects[@]}" "$stage/inherits.object" "$stage/level_app.object"
install -m 0444 "$stage/inherits.mir" "$receipt/levels-inherits.mir"
install -m 0444 "$stage/level_app.mir" "$receipt/levels-app.mir"
status levels level_app 7 "$stage/inherits.mir" "$stage/level_app.mir"
capture levels-main level_app.mir level_app::main
for f in seven keep same;do capture "levels-$f" inherits.mir "inherits::$f"; done
phase=negative-actual-borrow-and-target
python3 - "$RUNNER_TEMP/borrowed-native.zip" "$stage/borrowed.mir" <<'PY'
from pathlib import Path
from zipfile import ZipFile
import hashlib,sys
a,b=map(Path,sys.argv[1:])
assert hashlib.sha256(a.read_bytes()).hexdigest()=='e554cbb425666147a6a21ff2769506385a2c82e763d966e1cd84e3f3df5d362c'
with ZipFile(a) as z:
 d=z.read('proved.mir')
 assert 0<len(d)<262144
 b.write_bytes(d)
PY
if $RUN_UNDER "$stage/wasmreader" wasm32-wasi-preview1 "$stage/borrowed.mir" proved::reset >"$receipt/borrowed.part" 2>"$receipt/borrowed.rejection"; then
  echo 'borrow escaped without explicit contract'; exit 1
fi
test ! -s "$receipt/borrowed.part"
grep -Fx 'v3 cannot infer borrow ownership' "$receipt/borrowed.rejection"
if $RUN_UNDER "$stage/wasmreader" rv64-linux-lp64d "$stage/frugal.mir" frugal::half >"$receipt/rv64.part" 2>"$receipt/rv64.rejection"; then
  echo 'wrong ISA admitted'; exit 1
fi
test ! -s "$receipt/rv64.part"
grep -Fx 'unrecognized v3 target' "$receipt/rv64.rejection"
install -m 0444 "$K27/export-v3.rt" "$receipt/export-v3.rt"
sha256sum "$compiler" | cut -d' ' -f1 >"$receipt/compiler.sha256"
sha256sum "$RUNNER_TEMP/stage5-accepted.zip" | cut -d' ' -f1 >"$receipt/compiler-archive.sha256"
sha256sum "$stage/wasmreader" | cut -d' ' -f1 >"$receipt/exporter.sha256"
cat "$receipt"/*.jsonl
phase=complete
