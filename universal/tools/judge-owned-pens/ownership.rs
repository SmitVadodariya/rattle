// SPDX-License-Identifier: Apache-2.0
// Compiled only in an isolated Linux worktree as a #[cfg(test)] submodule of door.
use super::*;
use std::cell::{Cell, RefCell};

thread_local! {
    static ROTATE: Cell<bool> = const { Cell::new(false) };
    static WIRE: RefCell<Vec<(Vec<u8>, Vec<u8>)>> = const { RefCell::new(Vec::new()) };
    static CREDIT: RefCell<Vec<(usize,usize,usize,usize,usize)>> = const { RefCell::new(Vec::new()) };
}

// Lifetime ties this non-clonable pair to its originating session. There is no
// method accepting a second session and no shared-table subtraction.
struct Parked<'s> { session: &'s Session, machine: Pen, loader: Pen }
impl<'s> Parked<'s> {
    fn take(session:&'s Session, mut hand:Box<Hand>)->Self {
        let machine=hand.m.with(|m| {
            assert!(!m.pen.owner_probe_state().0);
            std::mem::take(&mut m.pen)
        });
        assert!(!hand.buf.pen.owner_probe_state().0);
        let loader=std::mem::take(&mut hand.buf.pen);
        // All references into this owner ended before any arena is dropped.
        drop(hand);
        Self{session,machine,loader}
    }
    fn resume(self)->Result<Box<Hand>,Self> {
        let Some(mut next)=Hand::new(&self.session.g) else {return Err(self)};
        assert_eq!(next.m.with(|m|m.pen.owner_probe_state()),(false,0));
        assert_eq!(next.buf.pen.owner_probe_state(),(false,0));
        next.m.with(|m|m.pen=self.machine);
        next.buf.pen=self.loader;
        Ok(Box::new(next))
    }
}

fn between(door:&Door,frame:&[u8],reply:&[u8]){
    WIRE.with(|t|t.borrow_mut().push((frame.to_vec(),reply.to_vec())));
    if !ROTATE.with(Cell::get){return}
    let s=door.session.as_deref().unwrap();
    let mut holding=s.hands.lock().unwrap();
    assert_eq!(holding.len(),1);
    let mut hand=holding.pop().unwrap();
    assert_eq!(std::ptr::from_ref(hand.as_ref()).addr(),door.last);
    let pre=s.g.rooms.load(Relaxed);
    assert_eq!(pre,hand.room);
    let before=s.g.terms.owner_probe_taken();
    let (ma,lo)=(hand.m.with(|m|m.pen.owner_probe_state()),hand.buf.pen.owner_probe_state());
    let esc=Parked::take(s,hand);
    assert_eq!(s.g.rooms.load(Relaxed),0,"no other machine or hand was allocated while retiring");
    assert_eq!(esc.machine.owner_probe_state(),ma);
    assert_eq!(esc.loader.owner_probe_state(),lo);
    assert_eq!(s.g.terms.owner_probe_taken(),before);
    let mut replacement=match esc.resume(){Ok(v)=>v,Err(_held)=>panic!("normal replacement unavailable")};
    assert_eq!(replacement.m.with(|m|m.pen.owner_probe_state()),ma);
    assert_eq!(replacement.buf.pen.owner_probe_state(),lo);
    assert_eq!(s.g.terms.owner_probe_taken(),before);
    let after=s.g.rooms.load(Relaxed);
    assert_eq!(after,replacement.room);
    holding.push(replacement);
    CREDIT.with(|v|v.borrow_mut().push((ma.1,lo.1,before,pre,after)));
}

#[allow(dead_code)]
mod fixture { include!("original-public.inc"); }

#[test]
fn same_session_two_pens_move_after_real_completed_frames_without_overlapping_rooms() {
    ROTATE.with(|v|v.set(false)); WIRE.with(|v|v.borrow_mut().clear());
    fixture::run_original_case();
    let control=WIRE.with(|v|std::mem::take(&mut *v.borrow_mut()));
    ROTATE.with(|v|v.set(true));
    fixture::run_original_case();
    let rotated=WIRE.with(|v|std::mem::take(&mut *v.borrow_mut()));
    let receipts=CREDIT.with(|v|std::mem::take(&mut *v.borrow_mut()));
    assert_eq!(control.len(),4); assert_eq!(rotated.len(),4); assert_eq!(receipts.len(),4);
    let mut exact=0;
    for ((cf,cr),(rf,rr)) in control.iter().zip(rotated.iter()){
        assert_eq!(cf,rf);
        assert_eq!(cr[0],rr[0]);
        exact+=usize::from(cr==rr);
    }
    assert_eq!(rotated.iter().map(|v|v.1[0]).collect::<Vec<_>>(),vec![0,0,2,2]);
    assert!(receipts.iter().any(|(a,b,_,_,_)|*a>0&&*b>0),"real fixture must exercise BOTH credit owners, not empty Pens");
    for (i,(a,b,t,w,n)) in receipts.into_iter().enumerate(){
        println!("gate=owner_swap frame={} machine_unspent={} loader_unspent={} shared_table_taken_or_reserved={} old_room_words={} intermediate_room_words=0 new_room_words={}",i+1,a,b,t,w,n);
    }
    println!("gate=owner_swap original_frames=4 control_frames=4 yes=2 exact_TypeMismatch=2 byte_identical_replies={exact} checked_same_Door=true os=linux");
}
