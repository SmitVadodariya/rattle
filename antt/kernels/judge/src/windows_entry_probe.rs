// SPDX-License-Identifier: Apache-2.0
//! Actual public refusal and private bounded real-entry Win64 tests.
use super::*;
use crate::raw::{fixture_backed_bytes,fixture_ballast};

const UNAVAILABLE: [u8;9] = [3,7,0,0,0,0,0,0,0];

fn axiom(id:u64, announce_level:bool)->Vec<u8> {
    let mut frame=Vec::new();
    for n in [u64::MAX,u64::MAX,1,id,1,4,0] { put(&mut frame,n); }
    if announce_level { frame.extend([0,0]); }
    frame.extend([0,0,1,0]);
    frame
}

#[test]
fn default_windows_startup_remains_disabled() {
    let before=fixture_backed_bytes();
    let k=Kernel::open();
    assert!(k.0.is_none());
    let mut d=k.connect();
    let mut out=Vec::new();
    assert!(d.exchange(&axiom(9,true),0,&mut out));
    assert_eq!(out,UNAVAILABLE);
    assert_eq!(fixture_backed_bytes(),before);
    println!("ordinary_windows_startup_refuses=true public_unavailable_wire=030700000000000000 actual_backing_allocated=false feature_budget={}",cfg!(feature="win-budget-preflight"));
}

#[test]
fn real_windows_startup_capacity_refusal_then_real_door_and_rest() {
    let baseline=fixture_backed_bytes();
    let ballast=fixture_ballast(58 << 20).expect("actual committed test ballast");
    assert_eq!(fixture_backed_bytes(),baseline+(58<<20));
    let unavailable=Kernel::open_windows_fixture();
    assert!(unavailable.0.is_none());
    assert_eq!(fixture_backed_bytes(),baseline+(58<<20));
    let mut failed=unavailable.connect();
    let mut refused=Vec::new();
    assert!(failed.exchange(&axiom(9,true),0,&mut refused));
    assert_eq!(refused,UNAVAILABLE);
    drop(ballast);
    assert_eq!(fixture_backed_bytes(),baseline);

    let k=Kernel::open_windows_fixture();
    assert!(fixture_backed_bytes()>baseline);
    let session=k.0.as_deref().expect("genuine rules and Session");
    let mut d=k.connect();
    let mut first=Vec::new();
    assert!(d.exchange(&axiom(9,true),0,&mut first));
    assert_eq!(first.first(),Some(&0));
    let completed=first.clone();
    let backing_with_hand=fixture_backed_bytes();
    let old_hand=d.last;
    {
        let mut hands=session.hands.lock().unwrap();
        let hand=hands.iter_mut().find(|h|std::ptr::from_ref(h.as_ref()).addr()==old_hand).unwrap();
        hand.m.with(|m|m.rest());
    }
    assert_eq!(fixture_backed_bytes(),backing_with_hand);
    let mut next=Vec::new();
    assert!(d.exchange(&axiom(10,false),0,&mut next));
    assert_eq!(next.first(),Some(&0));
    assert_eq!(first,completed);
    assert_eq!(d.last,old_hand);
    assert!(session.g.standing(0,9).is_some());
    assert!(session.g.standing(0,10).is_some());
    drop(k); // the live Door's Arc still owns true Globals/backed Session
    assert!(fixture_backed_bytes()>baseline);
    drop(d);
    assert_eq!(fixture_backed_bytes(),baseline);
    println!("bounded_real_session=true backing_cap_refused=true actual_recovery=true original_full_rest=true same_owner_after_rest=true completed_replies_intact=true final_arc_returns_backing=true");
}
