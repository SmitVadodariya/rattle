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

#[cfg(feature="win-budget-preflight")]
#[test]
#[ignore = "must run in its own disposable test process because Job membership is permanent"]
fn actual_win32_job_limits_real_judge_admission_then_recovers() {
    use crate::raw::fixture_alloc_error;
    use crate::windows_budget::fixture_job::{Job,private_commit};

    let ledger=fixture_backed_bytes();
    assert_eq!(ledger,0,"expected standalone disposable test process");
    let job=Job::new().expect("private anonymous native Job");
    let prior=private_commit();
    let small=(prior+(5<<20)+4095)&!4095;
    job.cap(small).expect("set low actual Win32 process memory limit");
    job.attach_current_process().expect("join disposable process to its own Job");

    assert_eq!(fixture_alloc_error(),None);
    let k=Kernel::open_windows_fixture();
    assert!(k.0.is_none());
    assert_eq!(fixture_backed_bytes(),ledger);
    let refusal=fixture_alloc_error().expect("actual VirtualAlloc failure, not local ledger refusal");
    assert_eq!(refusal,1455,"expected Win32 ERROR_COMMITMENT_LIMIT");
    let mut no=k.connect();
    let mut out=Vec::new();
    assert!(no.exchange(&axiom(9,true),0,&mut out));
    assert_eq!(out,UNAVAILABLE);
    let big=small+(96<<20);
    job.cap(big).expect("raise only the disposable Job limit");
    let k=Kernel::open_windows_fixture();
    let mut yes=k.connect();
    let mut bytes=Vec::new();
    assert!(yes.exchange(&axiom(9,true),0,&mut bytes));
    assert_eq!(bytes.first(),Some(&0));
    assert!(k.0.as_deref().expect("actual Session").g.standing(0,9).is_some());
    assert_eq!(fixture_alloc_error(),None);
    let ready_charge=fixture_backed_bytes();
    let ready_commit=private_commit();
    assert!(ready_charge>ledger && ready_commit>prior);
    drop(k);
    drop(yes);
    assert_eq!(fixture_backed_bytes(),ledger);
    println!("actual_win32_job=true prior_private_commit={prior} low_job_cap={small} refusal={refusal} recovered_job_cap={big} ready_private_commit={ready_commit} ready_raw_commit={ready_charge} final_raw_commit={ledger}");
}

#[test]
#[ignore = "must be run alone because it selects the large disposable protocol profile"]
fn actual_machine_memory_retry_and_same_hand_recovery() {
    use std::cell::Cell;
    let n=LEAST+101; // Provably too many words for the original first heap.
    let k=Kernel::open_windows_full_protocol_fixture();
    let Session {g,..}=k.0.as_deref().expect("real larger Session");
    let mut hand=Hand::new(g).expect("original Hand owns Tied memory");
    assert_eq!(hand.room,LEAST);
    let large=hand.most;
    let before=fixture_backed_bytes();
    assert_eq!(large,1<<21);

    // Keep less than the larger candidate's first raw array free. This is
    // actual checked committed ballast, not an injected resource verdict.
    let ballast_bytes=(256<<20)-before-(2<<20);
    let ballast=fixture_ballast(ballast_bytes).expect("measured exclusive test backing");
    let runs=Cell::new(0);
    let mut cost=(0,0);
    hand.limits=(u64::MAX,u64::MAX,0);
    let work=|m:&mut Machine|->Res<bool>{
        runs.set(runs.get()+1);
        let heap=m.zeros(n); // Real extent limit, ownership, room check and commit advice.
        assert_eq!(heap.len(),n);
        assert!(heap.iter().all(|v| v.0==0));
        Ok(true)
    };
    assert!(matches!(hand.task(&[],&mut cost,work), Ok(Said::Limit(Limit::Memory))));
    assert_eq!(runs.replace(0),2);
    assert_eq!(hand.room,LEAST);
    assert_eq!(g.rooms.load(Relaxed),LEAST);
    assert_eq!(fixture_backed_bytes(),before+ballast_bytes);
    drop(ballast);
    assert_eq!(fixture_backed_bytes(),before);

    // Same actual Hand. First allocation reaches its real Memory limit; the
    // original Hand::task retries after actual Tied::another and rereads work.
    assert!(matches!(hand.task(&[],&mut cost,work), Ok(Said::Yes)));
    assert_eq!(runs.get(),2);
    assert_eq!(hand.room,large);
    assert_eq!(g.rooms.load(Relaxed),large);
    let bigger=fixture_backed_bytes();
    assert!(bigger>before && cost.1>=8*n as u64);
    drop(hand);
    assert_eq!(g.rooms.load(Relaxed),0);
    drop(k);
    assert_eq!(fixture_backed_bytes(),0);
    println!("actual_native_machine_retry=true typed_memory_with_ballast=true no_failed_growth_credit=true rounds_before_recovery=2 rounds_to_actual_yes=2 smaller_words={LEAST} larger_words={large} smaller_backing={before} larger_backing={bigger} working_words={n} cost_bytes={} final_backing=0",cost.1);
}
