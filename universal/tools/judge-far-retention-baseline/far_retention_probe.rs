// SPDX-License-Identifier: Apache-2.0
//! Observe real Linux Machine behavior only; never linked to a release binary.
use super::*;
use std::cell::{Cell as Flag, RefCell};
use std::collections::BTreeSet;
use std::panic::{AssertUnwindSafe,catch_unwind};

const HEAP:usize=1<<19;
const HALF_FAR:usize=1<<15;
const NEAR_FILL:usize=1<<13;
#[derive(Clone,Debug,PartialEq,Eq)]
struct State {
    near_bits:u32, near:usize, far_bits:u32, far:usize, hot:usize,
    kept:usize, met:usize, held:usize, born:usize, top:usize, outermost:Option<usize>,
}
impl State {
    fn read(m:&Machine<'_>)->Self {
        Self{near_bits:m.near.bits,near:m.near.taken,far_bits:m.far.bits,far:m.far.taken,hot:m.hot.taken,
            kept:m.kept.len(),met:m.met,held:m.held,born:m.born,top:m.top,
            outermost:m.outermost.map(|(v,_)|v.payload())}
    }
}
#[derive(Default)]
struct Trace {
    start:Option<State>, new_top:usize, prepared:Option<State>, done:Option<State>,
    near_rows:Vec<u64>, prepared_kept:Vec<u64>,
    tail_hints:Vec<(usize,u64,usize)>,
}
thread_local! {
    static ON:Flag<bool>=const{Flag::new(false)};
    static TRACE:RefCell<Trace>=RefCell::new(Trace::default());
}
pub(super) fn enter(m:&Machine<'_>,top:usize){
    if ON.with(Flag::get){
        TRACE.with(|s|{
            let mut trace=s.borrow_mut();
            assert!(trace.start.is_none());
            trace.start=Some(State::read(m));
            trace.new_top=top;
            trace.near_rows.extend(m.near.all());
        })
    }
}
pub(super) fn prepared(m:&Machine<'_>){
    if ON.with(Flag::get){
        TRACE.with(|s|{
            let mut s=s.borrow_mut();
            s.prepared=Some(State::read(m));
            s.prepared_kept.extend(m.kept.iter().copied());
        })
    }
}
pub(super) fn original_prefetch_input(k:usize,dense:usize,row:u64,logical:usize){
    if ON.with(Flag::get) && k+16>=dense{
        TRACE.with(|s|s.borrow_mut().tail_hints.push((k+16,row,logical)));
    }
}
pub(super) fn finished(m:&Machine<'_>){
    if ON.with(Flag::get){ TRACE.with(|s|s.borrow_mut().done=Some(State::read(m))) }
}
fn traced<T>(step:impl FnOnce()->T)->(std::thread::Result<T>,Trace){
    assert!(!ON.with(|v|v.replace(true)));
    TRACE.with(|s| *s.borrow_mut()=Trace::default());
    let out=catch_unwind(AssertUnwindSafe(step));
    ON.with(|x|x.set(false));
    (out,TRACE.with(|s|std::mem::take(&mut *s.borrow_mut())))
}
fn data()->Vec<[u64;4]>{
    // Dense bytes from the original real Judge session fixture, not fake rows.
    // Construct only distinct canonical 4-limb values; actual Machine publishes them.
    let mut seen=BTreeSet::new();
    let xs=include_bytes!("far_fixture.txt").windows(32).filter_map(|w|{
        let parts=std::array::from_fn(|k|u64::from_le_bytes(w[k*8..(k+1)*8].try_into().unwrap()));
        (parts[3]!=0 && seen.insert(parts)).then_some(parts)
    }).take(48000).collect::<Vec<_>>();
    assert!(xs.len()>=HALF_FAR+NEAR_FILL+8,"insufficient distinct physical fixture bytes");
    xs
}
fn with_machine(run:impl FnOnce(&mut Machine<'_>)){
    let g=Globals::new(1<<20);
    let rules=crate::kan::start(&g,&mut Pen::default());
    assert!(g.rules.set(rules).is_ok());
    let mem=Memory::new(HEAP).unwrap();
    let mut m=Machine::new(&g,&mem);
    m.begin(1<<37,1<<24,0);
    assert_eq!(m.far.rows.len(),1<<16);
    run(&mut m);
}
fn push(m:&mut Machine,parts:[u64;4])->Val{
    let v=m.wide(4,|i|parts[i]);
    assert_eq!(m.header(v).kind(),Kind::Big);
    assert_eq!(m.parts(v).len(),4);
    v
}
fn far_pos(m:&Machine,v:Val)->Result<usize,usize>{
    m.find(&m.far,m.hash(v),m.header(v),m.parts(v))
}
fn publish_to_pressure(m:&mut Machine,xs:&[[u64;4]],keep_one:bool)->Vec<Val>{
    let mut made=Vec::new();
    while m.far.taken<HALF_FAR{
        let v=push(m,xs[made.len()]);
        made.push(v);
        if keep_one && m.far.taken==NEAR_FILL && m.kept.is_empty(){
            let v=made[64];
            assert_eq!(far_pos(m,v),Ok(v.payload()));
            m.keep(v,1024);
            assert_eq!(m.kept.len(),1);
        }
    }
    assert_eq!(m.far.taken,HALF_FAR);
    assert_eq!(m.far.bits,16);
    assert_eq!((m.near.bits,m.near.taken),(14,0));
    made
}
fn fill_near_except_last(m:&mut Machine,xs:&[[u64;4]],made:&mut Vec<Val>)->Val{
    let promised=push(m,xs[made.len()]);
    made.push(promised);
    assert!(promised.payload()>=m.born);
    // The actual caller normally saves this for pass_on_rows. Use a genuine
    // published Val and the same public(crate) deferred-retention slot, not a fake row.
    assert!(m.outermost.replace((promised,1024)).is_none());
    while m.near.taken<NEAR_FILL-1{
        assert!(made.len()<HALF_FAR+NEAR_FILL+3);
        let v=push(m,xs[made.len()]);
        made.push(v);
    }
    assert_eq!(m.near.taken,NEAR_FILL-1);
    assert_eq!(m.far.taken,HALF_FAR);
    promised
}
fn words(table:&Table)->Vec<u64>{
    table.rows.range(0..1usize<<table.bits).iter().map(Cell::get).collect()
}
fn written(name:&str,rows:&[u64]){
    let dir=std::env::var_os("FAR_OUTPUT").unwrap();
    let bytes=rows.iter().flat_map(|w|w.to_le_bytes()).collect::<Vec<_>>();
    std::fs::write(std::path::Path::new(&dir).join(name),bytes).unwrap();
}

#[test]
fn actual_low_use_far_retention_and_readable_rest(){
    let xs=data();
    with_machine(|m|{
        let mut made=publish_to_pressure(m,&xs,true);
        let kept=made[64];let discard=made[73];
        assert_eq!(far_pos(m,discard),Ok(discard.payload()));
        assert_eq!(m.met,0);
        let outer=fill_near_except_last(m,&xs,&mut made);
        let (last,trace)=traced(|| push(m,xs[made.len()]));
        let last=last.unwrap();
        let (before,prepared,done)=(trace.start.unwrap(),trace.prepared.unwrap(),trace.done.unwrap());
        assert_eq!((before.far,before.met,before.kept,before.outermost),(HALF_FAR,0,1,Some(outer.payload())));
        assert_eq!(trace.near_rows.len(),NEAR_FILL);
        assert_eq!((prepared.far,prepared.kept,prepared.held,prepared.outermost),(2,2,2,None));
        assert_eq!((done.near,done.far,done.born),(0,NEAR_FILL+2,trace.new_top));
        assert_eq!(m.far.bits,16);
        assert_eq!(far_pos(m,kept),Ok(kept.payload()));
        assert!(far_pos(m,discard).is_err());
        assert_eq!(far_pos(m,outer),Ok(outer.payload()));
        assert_eq!(far_pos(m,last),Ok(last.payload()));
        assert_ne!(m.first_over(outer.payload()).get() & LASTS,0);
        assert_ne!(m.first_over(kept.payload()).get() & LASTS,0);

        // Independently apply original linear vacancy rule to two actual
        // kept rows followed by the captured real near slot order.
        let mut oracle=vec![0_u64;1<<16];
        for r in trace.prepared_kept.iter().chain(trace.near_rows.iter()).copied(){
            let home=(r>>48) as usize;
            let place=(home..home+256).map(|i|i&65535).find(|&i|oracle[i]==0).unwrap();
            oracle[place]=r;
        }
        assert_eq!(words(&m.far),oracle);
        let outer_copies=oracle.iter().filter(|&&r|r!=0 && (r & !HASH) as usize==outer.payload()).count();
        assert_eq!(outer_copies,2,"actual far stores both kept and near occurrence");
        assert_eq!(trace.tail_hints.len(),16);
        assert_eq!(trace.tail_hints.first().unwrap().0,NEAR_FILL);
        assert_eq!(trace.tail_hints.last().unwrap().0,NEAR_FILL+15);
        assert!(trace.tail_hints.iter().all(|&(i,_,span)|i<span));
        let nz=trace.tail_hints.iter().filter(|&&(_,word,_)|word!=0).count();
        written("low-use-far.bin",&oracle);

        let before_committed=m.committed;
        let at=made.iter().rev().map(|v|v.payload()).find(|&at|{
            at>=USUAL+1024 && at+1024<before_committed && m.heap.range(at..at+1)[0].get()!=0
        }).expect("actual nonzero published cell well inside released pages");
        let retained_cell=&m.heap.range(at..at+1)[0];
        let address=std::ptr::from_ref(retained_cell).addr();
        let word=retained_cell.get();
        assert_ne!(word,0);
        // Real old Linux contract: this raw Cell borrow is still readable.
        // No old retired Val is reused after rest.
        m.rest();
        assert_eq!(std::ptr::from_ref(retained_cell).addr(),address);
        assert_eq!(retained_cell.get(),0);
        assert_eq!(m.committed,USUAL);
        assert_eq!((m.far.bits,m.far.taken,m.hot.taken,m.born,m.met,m.held,m.kept.len()),(FIRST,0,0,0,0,0,0));
        assert!(m.outermost.is_none());
        println!("actual_far_low_use before_far={} retained_before={} prepared_far={} copied_near={} final_far={} retained_old=true discarded_old=true outermost_rows={} born={} prefetch_tail=8192..8207 nonzero_tail={} rest_logical_words={}->{} old_cell_readable_zero=true end_far=0",
            before.far,before.kept,prepared.far,trace.near_rows.len(),done.far,outer_copies,done.born,nz,before_committed,m.committed);
    });
}

#[test]
fn actual_high_use_far_growth_exhausts_logical_table_before_migration(){
    let xs=data();
    with_machine(|m|{
        let mut made=publish_to_pressure(m,&xs,false);
        let cap=m.far.rows.len();
        let target=HALF_FAR/256;
        for i in 64..made.len(){
            if m.met>target{break}
            let v=made[i];
            assert_eq!(far_pos(m,v),Ok(v.payload()));
            assert_eq!(push(m,xs[i]),v,"genuine old object lookup must not allocate");
        }
        assert_eq!(m.met,target+1);
        let outer=fill_near_except_last(m,&xs,&mut made);
        let actual_old=words(&m.far);
        let inherited_born=m.born;
        let prior_top=m.top;
        let (attempt,trace)=traced(|| push(m,xs[made.len()]));
        let err=attempt.unwrap_err();
        assert_eq!(err.downcast_ref::<Limit>(),Some(&Limit::Memory));
        let before=trace.start.unwrap();
        assert_eq!((before.far,before.met,before.near,before.outermost),(HALF_FAR,target+1,NEAR_FILL,Some(outer.payload())));
        assert!(trace.prepared.is_none()&&trace.done.is_none()&&trace.tail_hints.is_empty());
        assert_eq!(m.far.bits,16);
        assert_eq!(crate::heap_tables::grown_table_bits(m.far.bits),17);
        assert_eq!(cap,1<<16);
        assert_eq!(words(&m.far),actual_old);
        assert_eq!(m.far.taken,HALF_FAR);
        assert_eq!((m.born,m.top,m.met,m.held),(inherited_born,prior_top,0,0));
        assert_eq!(m.near.taken,NEAR_FILL,"pending near row exists, not a published complete object");
        assert!(m.outermost.is_none());
        assert_eq!(m.kept.len(),1);
        assert_ne!(m.first_over(outer.payload()).get() & LASTS,0);
        written("growth-failure-far.bin",&actual_old);
        println!("actual_far_natural_memory_limit far_rows={} far_capacity={} requested_rows={} real_old_hits={} cleared_met={} expected_unfinished_rows={} born_unchanged=true top_unchanged=true old_far_bytes_unchanged=true outermost_already_retained=true no_prefetch_before_refusal=true owner_discarded=true",
            m.far.taken,cap,1usize<<17,before.met,m.met,m.near.taken);
        // Deliberately discard this partial Machine, never use it as oracle for another task.
    });
}
