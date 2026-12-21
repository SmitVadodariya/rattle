
from pathlib import Path
import sys
d=Path(sys.argv[1])
def insert(path,old,new,helper):
    p=Path(path)
    s=p.read_text()
    assert s.count(old)==1,(path,old)
    p.write_text(s.replace(old,new)+ "\n"+(d/helper).read_text())
insert("compiler/driver/src/passes/lowering.rt",
       "        lower_body(tested, scratch, id, body, place, out)?;",
       """        if id == ItemId::root("variants").child("lent") {
            if trace_exact_loan(admitted, body, id).is_none() {
                println!("{{\\\"kind\\\":\\\"same-admission-refused\\\"}}");
            }
        }
        lower_body(tested, scratch, id, body, place, out)?;""", "trace-driver.rt")
insert("compiler/lower/src/emitter.rt",
       "            self.statement(walk, statement)?;",
       """            let traced=matches!(*statement, Statement::Call(..));
            let old=if traced { self.work.out.as_body().byte_len() } else { 0 };
            self.statement(walk, statement)?;
            if traced {
                trace_direct_call(function, point, statement,
                    self.work.out.as_body().byte_len().saturating_sub(old),
                    self.work.out.as_body());
            }""", "trace-emitter.rt")
