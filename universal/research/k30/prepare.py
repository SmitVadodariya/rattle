"""Build an experimental human-format-free exporter at the pinned compiler seam."""
from pathlib import Path
import sys
p,d,tail=map(Path,sys.argv[1:])
d.mkdir(exist_ok=True)
prev=(p/'universal/tools/stage-five-iterator.sh').read_text()
pre=prev.split('phase=measure-original-and-core\n')[0]
assert len(pre)<len(prev) and 'phase=reader-link' in pre and 'phase=library-MIR' in pre
pre=pre.replace('$(git rev-parse HEAD) == "$GITHUB_SHA"','$(git rev-parse HEAD) == "9956ed0e130650c6f55972c27ff627444f58354b"')
pre=pre.replace('receipt=$RUNNER_TEMP/stage5-040-iterator','receipt=$RUNNER_TEMP/k30-export-receipt')
old='"$repo/universal/tools/stage-five-iterator-reader.rt"'
assert pre.count(old)==1
pre=pre.replace(old,'"$K30/borrow-observer.rt"')
pinned='compiler/mir compiler/limits)'
extra='compiler/mir compiler/limits compiler/base compiler/body compiler/borrowck compiler/driver compiler/driver/files compiler/engine compiler/pool compiler/types compiler/backend/abi/layout)'
assert pre.count(pinned)==1
pre=pre.replace(pinned,extra)
for n in ('metadata.rt','observe-native.rt','trace-driver.rt','trace-emitter.rt','instrument.py','verify-receipt.py'):
    (d/n).write_bytes((tail.parent/n).read_bytes())
(d/'borrow-observer.rt').write_bytes((tail.parent/'borrow-observer.rt').read_bytes())
pre=pre.replace('phase=reader-compile\n', (tail.parent/'compile-instrumented.sh').read_text()+'\nphase=reader-compile\n')
(d/'export-run.sh').write_text(pre+tail.read_text())
