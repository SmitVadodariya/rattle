"""Gather the actual formatter/entry closure from original compiler-produced dependency MIR.
Do not execute output, issue target syscalls or replace missing functions with host stubs."""
from pathlib import Path
import sys
D=Path(sys.argv[1]);r=(D/'reader.rt').read_text()
old='!matches!(args[3].as_str(),"scalar040::main" | "iterfixture::take7")'
assert r.count(old)==1
r=r.replace(old,'args[3].as_str().len()>500')
(D/'reader.rt').write_text(r)
s=(D/'run.sh').read_text().replace('receipt=$RUNNER_TEMP/k6-receipt','receipt=$RUNNER_TEMP/k11-receipt')
pre=s.split('phase=real-drop-inventory')[0];assert pre!=s and 'phase=library-MIR' in pre
pre+=r'''
phase=archive-original-entry-and-formatter-boundary
$RUN_UNDER "$stage/wasmreader" entry build/capsule/scalar040.mir 'scalar040::main' >"$receipt/original040.txt"
for n in core std os access global alloc heap; do
  $RUN_UNDER "$stage/wasmreader" index "$stage/$n.mir" > "$receipt/$n.symbols.tsv"
done
export K11_RECEIPT="$receipt" K11_STAGE="$stage"
python3 "$K6/graph.py"
sha256sum "$receipt"/{original040.txt,graph.json} > "$receipt/summary.sha256"
phase=complete
'''
(D/'run.sh').write_text(pre)
