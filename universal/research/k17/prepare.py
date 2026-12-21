import sys
from pathlib import Path
out,body=map(Path,sys.argv[1:])
s=out.read_text()
assert s.count('phase=exact-source-dispatch-and-raw-write')==1
out.write_text(s.split('phase=exact-source-dispatch-and-raw-write')[0].replace('k12-receipt','k17-receipt')+body.read_text())
