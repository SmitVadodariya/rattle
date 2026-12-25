from pathlib import Path
import sys
p,d,here=map(Path,sys.argv[1:]);d.mkdir(exist_ok=True)
prev=(p/'universal/tools/stage-five-iterator.sh').read_text()
pre,delimiter,_=prev.partition('phase=measure-original-and-core\n');assert delimiter
oldsha='$(git rev-parse HEAD) == "$GITHUB_SHA"';oldpath='"$repo/universal/tools/stage-five-iterator-reader.rt"'
assert pre.count(oldsha)==pre.count(oldpath)==1
pre=pre.replace(oldsha,'$(git rev-parse HEAD) == "9956ed0e130650c6f55972c27ff627444f58354b"').replace(oldpath,'"$K48/read.rt"').replace('receipt=$RUNNER_TEMP/stage5-040-iterator','receipt=$RUNNER_TEMP/k48-native')
for f in ('read.rt','leaf.rt','bridge.rt','driver.rt','gate.py'):(d/f).write_bytes((here/f).read_bytes())
(d/'run.sh').write_text(pre+(here/'tail.sh').read_text())
