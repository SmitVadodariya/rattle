"""Prepare genuine std stdout and formatter observations from pinned input and source."""
import csv,hashlib,sys
from pathlib import Path
K,D=map(Path,sys.argv[1:])
p=D/'reader.rt';r=p.read_text()
anchor='    let family=args[1].as_str()=="family"'
i=r.find(anchor); assert i>0
r=r[:i]+'''    if args[1].as_str()=="decl" && args.len()==4 {
        for d in unit.declarations() {
            let name=d.name();
            let name=name.as_str();
            if name==args[3].as_str() {
                println!("definition={name}\\titem={}\\ttyped={:?}",d.id().to_bits(),d.item().get());
                return Ok(());
            }
        }
        return Err(String::from("missing exact declaration"));
    }
'''+r[i:]
p.write_text(r)
p=D/'run.sh';s=p.read_text();anchor='phase=archive-original-entry-and-formatter-boundary'
assert s.count(anchor)==1
s=s.split(anchor)[0].replace('receipt=$RUNNER_TEMP/k11-receipt','receipt=$RUNNER_TEMP/k12-receipt')
(D/'compile.sh').write_text(s)
samples=(K.parent/'k4/evidence/samples.csv').read_bytes()
assert hashlib.sha256(samples).hexdigest()=='c4bdab702fcea4b2d66be47547da5ab3c0a01c6d626f415f7972f43aee9e0b5d'
raw=list(csv.DictReader(samples.decode().splitlines())); data=[int(r['actual']) for r in raw]
data=[0,1,2,9,10,99,100,999,1000,2147483647,2147483648,4294967294,4294967295]+data
assert len(data)==269
p=D/'formatsample.rt';p.write_text('#![dialect(Rust)]\nfn emit(value:u32){println!("{}",value);}\nfn main() {\n'+''.join(f'    emit({n}u32);\n' for n in data)+'}\n')
(D/'expected-formatsample.txt').write_text(''.join(f'{n}\n' for n in data))
(D/'iofixture.rt').write_text('''#![dialect(Rust)]
use std::io::Write;
fn main() -> u8 {
    let bytes = [b'R';8192];
    let n=match std::io::stdout().write_all(&bytes) {
        Ok(())=>0i32,
        Err(error)=> error.raw_os_error().unwrap_or(99),
    };
    eprintln!("seam_errno={}",n);
    0
}
''')
(D/'compile.sh').write_text(s+(K/'run-tail.sh').read_text())
