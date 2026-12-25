from pathlib import Path
import hashlib,zipfile
import sys
p,d,here=map(Path,sys.argv[1:]);d.mkdir(exist_ok=True)
prev=(p/'universal/tools/stage-five-iterator.sh').read_text();pre,delimiter,_=prev.partition('phase=sealed-core-input\n');assert delimiter
oldsha='$(git rev-parse HEAD) == "$GITHUB_SHA"';oldpath='"$repo/universal/tools/stage-five-iterator-reader.rt"';assert pre.count(oldsha)==pre.count(oldpath)==1
pre=pre.replace(oldsha,'$(git rev-parse HEAD) == "9956ed0e130650c6f55972c27ff627444f58354b"').replace(oldpath,'"$K40/read.rt"').replace('receipt=$RUNNER_TEMP/stage5-040-iterator','receipt=$RUNNER_TEMP/k40-evidence')
for f in ('read.rt','gate.py'):(d/f).write_bytes((here/f).read_bytes())
(d/'run.sh').write_text(pre+(here/'tail.sh').read_text())
zipped=here.parent/'k37/evidence/native.zip';assert hashlib.sha256(zipped.read_bytes()).hexdigest()=='7447cd30072b14755b3e4b9c1a2658a14c41bc639b88764309842b0ce837f32b'
with zipfile.ZipFile(zipped) as z:
    assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
    for tag in ('exact','wrong'):
        (d/(tag+'.mir')).write_bytes(z.read(tag+'-wrapper.mir'))
        (d/(tag+'.rt')).write_bytes(z.read(tag+'.rt'))
