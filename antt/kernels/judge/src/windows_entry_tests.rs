// SPDX-License-Identifier: Apache-2.0
//! Actual public refusal and private bounded real-entry Win64 tests.
use super::*;
use crate::raw::{fixture_backed_bytes, fixture_ballast, windows_managed_available};

const UNAVAILABLE: [u8; 9] = [3, 7, 0, 0, 0, 0, 0, 0, 0];

fn axiom(id: u64, announce_level: bool) -> Vec<u8> {
    let mut frame = Vec::new();
    for n in [u64::MAX, u64::MAX, 1, id, 1, 4, 0] {
        put(&mut frame, n);
    }
    if announce_level {
        frame.extend([0, 0]);
    }
    frame.extend([0, 0, 1, 0]);
    frame
}

#[test]
#[ignore = "must run alone; asserts exact process-wide BACKED ledger delta"]
fn ordinary_windows_startup_discloses_a_real_usable_session() {
    let before = fixture_backed_bytes();
    let k = Kernel::open();
    assert!(k.0.is_some());
    assert!(fixture_backed_bytes() > before);
    let mut d = k.connect();
    let mut out = Vec::new();
    assert!(d.exchange(&axiom(9, true), 0, &mut out));
    assert_eq!(out.first(), Some(&0));
    drop(k);
    drop(d);
    assert_eq!(fixture_backed_bytes(), before);
}

#[test]
#[ignore = "run alone; consumes most of the configured process backing ceiling"]
fn real_windows_startup_capacity_refusal_then_real_door_and_rest() {
    let baseline = fixture_backed_bytes();
    let ballast_bytes = windows_managed_available() - (6 << 20);
    let ballast = fixture_ballast(ballast_bytes).expect("actual committed test ballast");
    assert_eq!(fixture_backed_bytes(), baseline + ballast_bytes);
    let unavailable = Kernel::open_windows_fixture();
    assert!(unavailable.0.is_none());
    assert_eq!(fixture_backed_bytes(), baseline + ballast_bytes);
    let mut failed = unavailable.connect();
    let mut refused = Vec::new();
    assert!(failed.exchange(&axiom(9, true), 0, &mut refused));
    assert_eq!(refused, UNAVAILABLE);
    drop(ballast);
    assert_eq!(fixture_backed_bytes(), baseline);

    let k = Kernel::open_windows_fixture();
    assert!(fixture_backed_bytes() > baseline);
    let session = k.0.as_deref().expect("genuine rules and Session");
    let mut d = k.connect();
    let mut first = Vec::new();
    assert!(d.exchange(&axiom(9, true), 0, &mut first));
    assert_eq!(first.first(), Some(&0));
    let completed = first.clone();
    let backing_with_hand = fixture_backed_bytes();
    let old_hand = d.last;
    {
        let mut hands = session.hands.lock().unwrap();
        let hand = hands
            .iter_mut()
            .find(|h| std::ptr::from_ref(h.as_ref()).addr() == old_hand)
            .unwrap();
        hand.m.with(|m| m.rest());
    }
    assert_eq!(fixture_backed_bytes(), backing_with_hand);
    let mut next = Vec::new();
    assert!(d.exchange(&axiom(10, false), 0, &mut next));
    assert_eq!(next.first(), Some(&0));
    assert_eq!(first, completed);
    assert_eq!(d.last, old_hand);
    assert!(session.g.standing(0, 9).is_some());
    assert!(session.g.standing(0, 10).is_some());
    drop(k);
    assert!(fixture_backed_bytes() > baseline);
    drop(d);
    assert_eq!(fixture_backed_bytes(), baseline);
}

#[test]
#[ignore = "must run in its own disposable test process because Job membership is permanent"]
fn actual_win32_job_limits_real_judge_admission_then_recovers() {
    job_refusal_and_recovery(Kernel::open_windows_fixture);
}

#[test]
#[ignore = "must run in a separate process; sets a real Win32 Job cap"]
fn ordinary_public_job_refusal_and_recovery() {
    job_refusal_and_recovery(Kernel::open);
}

fn job_refusal_and_recovery(open: fn() -> Kernel) {
    use crate::raw::fixture_job::{Job, private_commit};

    let ledger = fixture_backed_bytes();
    assert_eq!(ledger, 0, "expected standalone disposable test process");
    let job = Job::new().expect("private anonymous native Job");
    let prior = private_commit();
    let small = (prior + (5 << 20) + 4095) & !4095;
    job.cap(small)
        .expect("set low actual Win32 process memory limit");
    job.attach_current_process()
        .expect("join disposable process to its own Job");

    let k = open();
    assert!(k.0.is_none());
    assert_eq!(fixture_backed_bytes(), ledger);
    let mut no = k.connect();
    let mut out = Vec::new();
    assert!(no.exchange(&axiom(9, true), 0, &mut out));
    assert_eq!(out, UNAVAILABLE);
    let big = small + (96 << 20);
    job.cap(big).expect("raise only the disposable Job limit");
    let k = open();
    let mut yes = k.connect();
    let mut bytes = Vec::new();
    assert!(yes.exchange(&axiom(9, true), 0, &mut bytes));
    assert_eq!(bytes.first(), Some(&0));
    assert!(
        k.0.as_deref()
            .expect("actual Session")
            .g
            .standing(0, 9)
            .is_some()
    );
    let ready_charge = fixture_backed_bytes();
    let ready_commit = private_commit();
    assert!(ready_charge > ledger && ready_commit > prior);
    eprintln!(
        "public_or_fixture_job before={prior} low_cap={small} high_cap={big} backed={ready_charge} private_commit={ready_commit} input={:?} refused={out:?} recovered={bytes:?}",
        axiom(9, true)
    );
    drop(k);
    drop(yes);
    assert_eq!(fixture_backed_bytes(), ledger);
}

#[test]
#[ignore = "must run alone; consumes most of the configured process backing ceiling"]
fn actual_machine_memory_retry_and_same_hand_recovery() {
    use std::cell::Cell;
    let n = LEAST + 101;
    let k = Kernel::open_windows_fixture();
    let Session { g, .. } = k.0.as_deref().expect("real Session");
    let mut hand = Hand::new(g).expect("original Hand owns Tied memory");
    assert_eq!(hand.room, LEAST);
    let large = hand.most;
    let before = fixture_backed_bytes();
    assert_eq!(large, if cfg!(antt_windows_strict) { 1 << 21 } else { 1 << 23 });

    let ballast_bytes = windows_managed_available() - (2 << 20);
    let ballast = fixture_ballast(ballast_bytes).expect("measured exclusive test backing");
    let runs = Cell::new(0);
    let mut cost = (0, 0);
    hand.limits = (u64::MAX, u64::MAX, 0);
    let work = |m: &mut Machine| -> Res<bool> {
        runs.set(runs.get() + 1);
        let heap = m.zeros(n);
        assert_eq!(heap.len(), n);
        assert!(heap.iter().all(|v| v.0 == 0));
        Ok(true)
    };
    assert!(matches!(
        hand.task(&[], &mut cost, work),
        Ok(Said::Limit(Limit::Memory))
    ));
    assert_eq!(runs.replace(0), 2);
    assert_eq!(hand.room, LEAST);
    assert_eq!(g.rooms.load(Relaxed), LEAST);
    assert_eq!(fixture_backed_bytes(), before + ballast_bytes);
    drop(ballast);
    assert_eq!(fixture_backed_bytes(), before);

    assert!(matches!(hand.task(&[], &mut cost, work), Ok(Said::Yes)));
    assert_eq!(runs.get(), 2);
    assert_eq!(hand.room, large);
    assert_eq!(g.rooms.load(Relaxed), large);
    let bigger = fixture_backed_bytes();
    assert!(bigger > before && cost.1 >= 8 * n as u64);
    drop(hand);
    assert_eq!(g.rooms.load(Relaxed), 0);
    drop(k);
    assert_eq!(fixture_backed_bytes(), 0);
}

/// Run in its own process: observe public Kernel::open, and retain owners/Doors
/// across admissions. This tests bounded concurrency honestly; it does not
/// assert that 200 independent eager Windows heaps can all fit within the selected profile.
#[test]
#[ignore = "must run alone; holds multiple public sessions against the process-wide ceiling"]
fn ordinary_public_sessions_refuse_without_poisoning_existing_or_future_owners() {
    // Original public cheap.rs transaction: Type 0 = Type 0 within 1 MiB.
    const FRAME: [u8; 15] = [99, 0x80, 0x80, 0x40, 5, 1, 4, 0, 0, 0, 0, 0, 1, 0, 0];
    // The original first frame announces level 0. A subsequent request on
    // the same Door must refer to it without repeating its payload.
    const KNOWN: [u8; 13] = [99, 0x80, 0x80, 0x40, 5, 1, 4, 0, 0, 0, 1, 0, 0];
    let exchange = |door: &mut Door, frame: &[u8]| {
        let mut out = Vec::new();
        assert!(
            door.exchange(frame, 0, &mut out),
            "request={frame:?} answer={out:?}"
        );
        out
    };
    let start = fixture_backed_bytes();
    assert_eq!(start, 0, "run this test in a fresh process");
    let live = Kernel::open();
    assert!(live.0.is_some());
    let mut survivor = live.connect();
    drop(live); // the public Door still owns this session
    let original = exchange(&mut survivor, &FRAME);
    assert_eq!(original.first(), Some(&0));
    let mut admitted = vec![];
    let mut refused = vec![];
    let mut outputs = vec![original.clone()];
    for _ in 1..200 {
        let k = Kernel::open();
        let mut d = k.connect();
        let actual = exchange(&mut d, &FRAME);
        if k.0.is_some() {
            assert_eq!(actual.first(), Some(&0));
            admitted.push(d);
        } else {
            assert_eq!(actual.as_slice(), UNAVAILABLE);
            refused.push(d);
        }
        outputs.push(actual);
    }
    assert!(!admitted.is_empty(), "tested independently held sessions");
    assert!(!refused.is_empty(), "actual capacity refusal was reached");
    assert_eq!(exchange(&mut survivor, &KNOWN).first(), Some(&0));
    let at_pressure = fixture_backed_bytes();
    let held = admitted.len() + 1;
    drop(admitted);
    assert!(fixture_backed_bytes() < at_pressure);
    let after = Kernel::open();
    let mut reopened = after.connect();
    let recovered = exchange(&mut reopened, &FRAME);
    assert_eq!(recovered.first(), Some(&0));
    let still_refused = exchange(&mut refused[0], &FRAME);
    assert_eq!(
        still_refused.as_slice(),
        UNAVAILABLE,
        "the unavailable Door must remain fail-closed"
    );
    let still_live = exchange(&mut survivor, &KNOWN);
    assert_eq!(still_live.first(), Some(&0));
    eprintln!(
        "public_capacity attempted={} admitted={} refused={} initial_frame={:?} held_frame={:?} outputs={:?} recovered={:?} old_refused={:?} survivor={:?}",
        outputs.len(),
        held,
        refused.len(),
        FRAME,
        KNOWN,
        outputs,
        recovered,
        still_refused,
        still_live
    );
    drop((reopened, after, refused, survivor));
    assert_eq!(fixture_backed_bytes(), start, "all backing owners retired");
}
