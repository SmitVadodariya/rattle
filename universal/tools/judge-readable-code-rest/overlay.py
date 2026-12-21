# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import subprocess
import sys
work=Path(sys.argv[1]).resolve()
root=work/"antt/kernels/judge/src"
outer=Path(__file__).resolve().parent
for name,sha in [
    ("code.rs","0a4af2a9e5e05ba4560219b4714dc49933319983"),
    ("machine.rs","5aef36930ebd191e17c1b532097b3db30d7c4845"),
]:
    assert subprocess.check_output(["git","hash-object",str(root/name)]).decode().strip()==sha
c=root/"code.rs"
m=root/"machine.rs"
(root/"code_rest_probe.rs").write_bytes((outer/"code_rest_probe.rs").read_bytes())
c.write_text(c.read_text()+'\n#[cfg(test)]\n#[path="code_rest_probe.rs"]\npub(crate) mod code_rest_probe;\n')
s=m.read_text()
start="        release(&self.text.all()[(USUAL / 8).min(self.code)..self.code]);"
finish="        self.put_code(&crate::code::FIXED);"
assert s.count(start)==s.count(finish)==1
s=s.replace(start,"        #[cfg(test)]\n        crate::code::code_rest_probe::note(self,0,self.code,self.charged,self.ends[0].0);\n"+start)
s=s.replace(finish,finish+"\n        #[cfg(test)]\n        crate::code::code_rest_probe::note(self,1,self.code,self.charged,self.ends[0].0);")
m.write_text(s)
