phase=export-sealed-raw-wrapper-mir
for tag in exact wrong; do
  install -m 0444 "$K40/$tag.mir" "$stage/$tag-wrapper.mir"
  cp "$stage/$tag-wrapper.mir" "$receipt/$tag-wrapper.mir"
  timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" diagnostic-only "$stage/$tag-wrapper.mir" 'listall::main' > "$receipt/$tag.debug.txt" 2> "$receipt/$tag.debug.stderr"
  rc=0
  timeout --kill-after=10s 80s $RUN_UNDER "$stage/wasmreader" source-facts-only "$stage/$tag-wrapper.mir" 'listall::main' > "$receipt/$tag.jsonl" 2> "$receipt/$tag.stderr" || rc=$?
  printf '%s\n' "$rc" > "$receipt/$tag.status"
done
cp "$K40/read.rt" "$receipt/reader.rt"
cp "$K40/exact.rt" "$K40/wrong.rt" "$receipt/"
phase=verify-exact-typed-delta
python3 "$K40/gate.py" "$receipt"
phase=complete
