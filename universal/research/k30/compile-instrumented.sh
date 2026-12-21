
phase=same-emission-link-inputs
python3 "$K30/instrument.py" "$K30"
deps=$( { dependencies compiler/lower; dependencies compiler/driver; } | sort -u )
for dep in $deps; do
 n=$(name "$dep")
 for kind in interface codegen-interface; do
  if [[ ! -e "$stage/$n.$kind" ]]; then install -m 0444 "$bodies/$n.$kind" "$stage/$n.$kind"; fi
 done
done
# Produce fresh baseline objects from actual pinned lower and driver copies. The
# public source interfaces are unchanged; driver is rebuilt to prevent earlier
# cross-crate inlining from replacing the tested lower implementation.
compile_k30() {
  local pkg=$1 input=$2
  if ! source_step "$compiler" "$stage" "$pkg" object >"$receipt/instrumented-$input.stdout" 2>"$receipt/instrumented-$input.stderr"; then
      cat "$receipt/instrumented-$input.stderr" >&2; return 1
  fi
  check_file "$stage/$input.object"
  install -m 0444 "$stage/$input.object" "build/capsule/$input.patched.object"
}
compile_k30 compiler/lower lower &
lowerpid=$!
compile_k30 compiler/driver driver &
driverpid=$!
failed=0
wait "$lowerpid" || failed=1
wait "$driverpid" || failed=1
test "$failed" = 0
for i in "${!links[@]}"; do
 case "${links[i]}" in
   build/capsule/lower.object|build/capsule/driver.object) links[i]="${links[i]%.object}.patched.object";;
 esac
done
sha256sum "$stage"/{driver,lower}.object >"$receipt/instrumented.sha256"
