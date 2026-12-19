"""Run a fresh JS process for every transcription fault. Require a real assertion failure."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import json

src=Path(__file__).with_name('provenance.cjs').read_text()
faults=[
    ('if(mem[capacity+i]!==id)id=0;', '/* trust the first byte */'),
    ('initialized?number:null','number'),
    ('view.getBigUint64(0,le)','view.getBigUint64(0,!le)'),
    ('[0,capacity,2*capacity]','[0,capacity]'),
    ('keys.indexOf(JSON.stringify(b.tag))','(b.tag && b.tag[0]==="function" ? 3 : keys.indexOf(JSON.stringify(b.tag)))'),
    ('src+n>capacity || dst+n>capacity','src+n>capacity || dst+n>capacity+1')
]
with TemporaryDirectory() as folder:
    script=Path(folder)/'case.cjs'
    def run(text):
        script.write_text(text)
        return subprocess.run(['node',str(script)],text=True,capture_output=True,timeout=40)
    baseline=run(src)
    baseline.check_returncode()
    summary=json.loads(baseline.stdout)
    if summary!={"mixes":122400,"invalid":8100,"overlaps":340,"lost":102968,"bounds":8,
                 "trace":"b7c5d1ebaeb936acb0f8b865f50dfce3418fa60c595271ccc51094a3a80339a1"}:
        raise ValueError(summary)
    for key,bad in faults:
        if src.count(key)!=1:
            raise ValueError(key)
        trial=run(src.replace(key,bad))
        if trial.returncode!=1 or "AssertionError" not in trial.stderr:
            raise RuntimeError((key,trial.returncode,trial.stderr[:300]))
        print("rejected",key)
    print("baseline and all six mutation controls passed")
