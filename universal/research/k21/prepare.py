"""Prepare compiler capture on the pinned compiler artifacts; no fork source edited."""
from pathlib import Path
import sys
p,d,rattle=map(Path,sys.argv[1:])
d.mkdir(exist_ok=True)
original=(p/'universal/tools/stage-five-iterator.sh').read_text()
pre=original.split('phase=measure-original-and-core\n')[0]
assert len(pre)<len(original) and 'phase=library-MIR' in pre
pre=pre.replace('$(git rev-parse HEAD) == "$GITHUB_SHA"','$(git rev-parse HEAD) == "9956ed0e130650c6f55972c27ff627444f58354b"')
pre=pre.replace('receipt=$RUNNER_TEMP/stage5-040-iterator','receipt=$RUNNER_TEMP/k21-receipt')
old='"$repo/universal/tools/stage-five-iterator-reader.rt"'
assert pre.count(old)==1
pre=pre.replace(old,'"$K21/reader.rt"')
source=(p/'universal/tools/stage-five-iterator-reader.rt').read_text()
old='!matches!(args[3].as_str(),"scalar040::main" | "iterfixture::take7")'
assert source.count(old)==1
(d/'reader.rt').write_text(source.replace(old,'args[3].as_str().len()>500'))
(d/'capture.sh').write_text(pre+rattle.read_text())
