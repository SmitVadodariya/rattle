"""Build an experimental human-format-free exporter at the pinned compiler seam."""
from pathlib import Path
import sys
p,d,tail=map(Path,sys.argv[1:])
d.mkdir(exist_ok=True)
prev=(p/'universal/tools/stage-five-iterator.sh').read_text()
pre=prev.split('phase=measure-original-and-core\n')[0]
assert len(pre)<len(prev) and 'phase=reader-link' in pre and 'phase=library-MIR' in pre
pre=pre.replace('$(git rev-parse HEAD) == "$GITHUB_SHA"','$(git rev-parse HEAD) == "9956ed0e130650c6f55972c27ff627444f58354b"')
pre=pre.replace('receipt=$RUNNER_TEMP/stage5-040-iterator','receipt=$RUNNER_TEMP/k27-export-receipt')
old='"$repo/universal/tools/stage-five-iterator-reader.rt"'
assert pre.count(old)==1
pre=pre.replace(old,'"$K27/export-v3.rt"')
(d/'export-v3.rt').write_bytes((tail.parent/'export-v3.rt').read_bytes())
(d/'export-run.sh').write_text(pre+tail.read_text())
