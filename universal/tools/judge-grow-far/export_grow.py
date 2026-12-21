# SPDX-License-Identifier: Apache-2.0
"""Add an observation of the real adequate-capacity Linux path, not a model."""
from pathlib import Path
import sys
p = Path(sys.argv[1]) / "antt/kernels/judge/src/far_retention_probe.rs"
s = p.read_text()

def change(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)

change("    tail_hints:Vec<(usize,u64,usize)>,", """    tail_hints:Vec<(usize,u64,usize)>,
    grown_far:Vec<u64>,
    pending_after_pass:Option<[u64;2]>,""")
change("            s.prepared_kept.extend(m.kept.iter().copied());", """            s.prepared_kept.extend(m.kept.iter().copied());
            if m.far.bits == 17 { s.grown_far = words(&m.far); }""")
change("    if ON.with(Flag::get){ TRACE.with(|s|s.borrow_mut().done=Some(State::read(m))) }", """    if ON.with(Flag::get){
        TRACE.with(|s| {
            let mut trace=s.borrow_mut();
            trace.done=Some(State::read(m));
            let at=trace.new_top-4;
            let raw=m.heap.range(at-1..at+1);
            trace.pending_after_pass=Some([raw[0].get(),raw[1].get()]);
        });
    }""")
change("fn with_machine(run:impl FnOnce(&mut Machine<'_>)){", """fn with_machine(run:impl FnOnce(&mut Machine<'_>)){
    with_machine_in(HEAP,run)
}
fn with_machine_in(heap_words:usize,run:impl FnOnce(&mut Machine<'_>)){""")
change("    let mem=Memory::new(HEAP).unwrap();","    let mem=Memory::new(heap_words).unwrap();")
change("    assert_eq!(m.far.rows.len(),1<<16);","    assert_eq!(m.far.rows.len(),heap_words/8);")
s += """
#[test]
fn actual_high_use_far_grows_in_adequate_owner_before_near_copy() {
    let xs=data();
    with_machine_in(1<<20, |m| {
        let mut made=publish_to_pressure(m,&xs,false);
        let cap=m.far.rows.len();
        assert_eq!(cap,1<<17);
        for i in 64..193 {
            let v=made[i];
            assert_eq!(far_pos(m,v),Ok(v.payload()));
            assert_eq!(push(m,xs[i]),v);
        }
        assert_eq!(m.met,129);
        let outer=fill_near_except_last(m,&xs,&mut made);
        let old_top=m.top;
        let before_flag=m.first_over(outer.payload()).get();
        let (last,trace)=traced(|| push(m,xs[made.len()]));
        let last=last.unwrap();
        let before=trace.start.unwrap();
        let prepared=trace.prepared.unwrap();
        let done=trace.done.unwrap();
        assert_eq!((before.far_bits,before.far,before.near,before.met),(16,32768,8192,129));
        assert_eq!((prepared.far_bits,prepared.far,prepared.near,prepared.held,prepared.met,prepared.kept),(17,32768,8192,0,0,1));
        assert_eq!((done.far_bits,done.far,done.near,done.held,done.met),(17,40960,0,0,0));
        assert_eq!(trace.grown_far.len(),cap);
        assert_eq!(trace.grown_far.iter().filter(|&&r|r!=0).count(),32768);
        assert_eq!(m.born,trace.new_top);
        assert_eq!(m.top,trace.new_top);
        assert_eq!(trace.tail_hints.len(),16);
        let actual=words(&m.far);
        let offered=actual.iter().copied().find(|r| *r!=0&&(*r & !HASH) as usize==last.payload()).unwrap();
        let raw=trace.pending_after_pass.unwrap();
        assert_eq!(raw[0],0);
        assert_eq!(raw[1],xs[made.len()][0]);
        for v in [made[64],made[73],outer,last] { assert_eq!(far_pos(m,v),Ok(v.payload())); }
        assert_eq!(actual.iter().filter(|&&r|r!=0&&(r & !HASH) as usize==outer.payload()).count(),1);
        let state=[cap as u64,m.far.bits as u64,m.far.taken as u64,m.near.bits as u64,m.near.taken as u64,
            m.held as u64,m.met as u64,u64::from(m.outermost.is_none()),m.kept.len() as u64,m.kept[0],
            before_flag,m.first_over(outer.payload()).get(),m.born as u64,old_top as u64,m.top as u64,
            raw[0],raw[1],m.header(last).0,offered];
        written("growth-success-far.bin",&actual);
        written("growth-success-tail.bin",&trace.tail_hints.iter().map(|r|r.1).collect::<Vec<_>>());
        written("growth-success-state.bin",&state);
        written("growth-before-copy.bin",&trace.grown_far);
        println!("linux_high_success actual_hits=129 grown_slots=131072 after_grow_before_near_rows=32768 completed_rows=40960 original_pre_pub_header_zero=true");
    });
}
"""
p.write_text(s)
