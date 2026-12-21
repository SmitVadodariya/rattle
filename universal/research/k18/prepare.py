"""Add a read-only selector for the already pinned actual compiler MIR literals."""
from pathlib import Path
import sys
d,body=map(Path,sys.argv[1:])
p=d/'reader.rt';r=p.read_text()
anchor='    if args[1].as_str()=="decl" && args.len()==4 {'
assert r.count(anchor)==1
r=r.replace(anchor,'''    if args[1].as_str()=="literals" && args.len()==3 {
        for d in unit.declarations() {
            let id=d.id().to_bits();
            if !matches!(id, 9515739817512359595 | 9516865717419458434 | 6083512580731614347 | 947859192230734538) { continue; }
            let mir::Declaration::Static(s)=d.item().get() else { return Err(String::from("not the requested static")); };
            if s.writable || s.id.to_bits()!=id { return Err(String::from("invalid static identity/mutability")); }
            let mir::Constant::Aggregate(_,0,values)=s.initial else { return Err(String::from("not byte aggregate literal")); };
            let Some(bytes)=values.as_bytes() else { return Err(String::from("not byte-backed literal")); };
            if bytes.len()>64 { return Err(String::from("literal length outside K18 bounds")); }
            print!("{}\\\\t{}\\\\t", id, bytes.len());
            for n in bytes { print!("{:02x}", *n); }
            println!();
        }
        return Ok(());
    }
'''+anchor)
p.write_text(r)
p=d/'compile.sh';s=p.read_text()
assert s.count('phase=exact-source-dispatch-and-raw-write')==1
p.write_text(s.split('phase=exact-source-dispatch-and-raw-write')[0].replace('k12-receipt','k18-receipt')+body.read_text())
