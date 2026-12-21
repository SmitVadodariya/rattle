"""Prepare the pinned Stage 5 native/official-interpreter oracle, with no replacement target program."""
from pathlib import Path
import sys
repo,out,tail=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True)
original=(repo/'universal/tools/stage-five-iterator.sh').read_text()
head=original.split('phase=reader-compile\n')[0]
lib='phase=sealed-core-input\n'+original.split('phase=sealed-core-input\n',1)[1].split('phase=measure-original-and-core\n',1)[0]
assert head.count('phase=preflight')==1 and lib.count('phase=library-MIR')==1
head=head.replace('$(git rev-parse HEAD) == "$GITHUB_SHA"','$(git rev-parse HEAD) == "9956ed0e130650c6f55972c27ff627444f58354b"').replace('receipt=$RUNNER_TEMP/stage5-040-iterator','receipt=$RUNNER_TEMP/k36-oracle')
(out/'run.sh').write_text(head+lib+tail.read_text())
