// SPDX-License-Identifier: Apache-2.0
//! Linux-only test overlay: stored outside the shipped kernel, runs real Door/Hand/Tied.
use super::*;
use std::cell::{Cell, RefCell};

struct Hit {
    wire: Vec<u8>,
    machine: (bool, usize),
    loader: (bool, usize),
    terms_taken: usize,
}
thread_local! {
    static ARM: Cell<bool> = const { Cell::new(false) };
    static HIT: RefCell<Option<Hit>> = const { RefCell::new(None) };
}
pub(super) fn armed() -> bool { ARM.with(Cell::get) }
pub(super) fn before_reset(m: &mut Machine<'_>, loader: &Pen, out: &[u8]) {
    if ARM.with(|flag| flag.replace(false)) {
        // Ensure the real machine Pen has an observable shared reservation. This single
        // setup is not a memory-exhaustion test. Its draft was closed by Hand::answer.
        m.terms.build(&mut m.pen).hold();
        let hit = Hit {
            wire: out.to_vec(),
            machine: m.pen.lifecycle_probe_snapshot(),
            loader: loader.lifecycle_probe_snapshot(),
            terms_taken: m.terms.lifecycle_probe_taken(),
        };
        HIT.with(|state| *state.borrow_mut() = Some(hit));
        crate::limit::limit(Limit::Memory);
    }
}
fn axiom(id: u64, announce_level: bool) -> Vec<u8> {
    // Same axiom-of-Type-0 pattern as the pinned public integration test (tests/door.rs).
    let mut frame = Vec::new();
    for n in [u64::MAX, u64::MAX, 1, id, 1, 4, 0] {
        put(&mut frame, n);
    }
    // The original Caller sends a level definition only on its first use per Door.
    if announce_level { frame.extend([0, 0]); }
    frame.extend([0, 0, 1, 0]);
    frame
}

#[test]
fn actual_reply_is_truncated_on_post_answer_memory_failure_and_owner_leaves_pool() {
    let prefix = [0x5a, 0xa5];
    let frame = axiom(9, true);
    let plain = Kernel::open();
    let mut normal = plain.connect();
    let mut expected = prefix.to_vec();
    assert!(normal.exchange(&frame, 0, &mut expected));
    assert_eq!(expected[2], 0, "pinned original axiom must be accepted");

    let constrained = Kernel::open();
    let session = constrained.0.as_deref().expect("real session");
    let mut failing = constrained.connect();
    let before = session.g.terms.lifecycle_probe_taken();
    ARM.with(|flag| flag.set(true));
    let mut out = prefix.to_vec();
    assert!(!failing.exchange(&frame, 0, &mut out));
    let hit = HIT.with(|state| state.borrow_mut().take()).expect("actual reset branch was entered");
    assert_eq!(hit.wire, expected, "real wire reply had already been framed before failure");
    assert_eq!(out, [prefix.as_slice(), FULL.0.as_bytes()].concat());
    assert!(failing.shut);
    assert!(session.g.standing(0, 9).is_some(), "prior admission already stood at this failure point");
    assert!(session.hands.lock().unwrap().is_empty(), "failed owner never returned to pool");
    assert_eq!(session.g.rooms.load(Relaxed), 0, "local owner refunded its room");
    assert!(!hit.machine.0 && !hit.loader.0, "drafts already closed before reset entry");
    assert!(hit.machine.1 > 0, "the failing machine had an actual Pen reservation");
    assert!(hit.terms_taken > before, "the test observed the real shared table reservations");
    assert_eq!(session.g.terms.lifecycle_probe_taken(), hit.terms_taken,
        "dropping the hand is not evidence that its shared Pen allowance was refunded");
    println!("fault_path wire_before_bytes={} original_yes={} closed={} idle_hands=0 local_rooms=0 machine_reserved={} loader_reserved={} taken_before={} taken_after={}",
        expected.len(), expected[2], failing.shut, hit.machine.1, hit.loader.1, before, hit.terms_taken);

    let mut new_door = constrained.connect();
    let mut fresh = Vec::new();
    assert!(new_door.exchange(&axiom(10, true), 0, &mut fresh));
    assert_eq!(fresh[0], 0);
    assert_eq!(session.hands.lock().unwrap().len(), 1);
    println!("different_public_door_accepted_next=true");
}

#[test]
fn clean_owner_can_be_reused_and_real_tied_replacement_moves_its_pen() {
    let k = Kernel::open();
    let session = k.0.as_deref().expect("real session");
    let mut door = k.connect();
    let mut first = Vec::new();
    assert!(door.exchange(&axiom(9, true), 0, &mut first));
    assert_eq!(first[0], 0);
    let first_owner = door.last;
    let mut second = Vec::new();
    assert!(door.exchange(&axiom(10, false), 0, &mut second), "{second:?}");
    assert_eq!(second[0], 0);
    assert_eq!(first_owner, door.last);
    let mut hands = session.hands.lock().unwrap();
    assert_eq!(hands.len(), 1);
    let hand = hands.last_mut().unwrap();
    assert_eq!(door.last, std::ptr::from_ref(hand.as_ref()).addr());
    let reserved = hand.m.with(|m| {
        m.terms.build(&mut m.pen).hold();
        m.pen.lifecycle_probe_snapshot()
    });
    assert_eq!(reserved.0, false);
    assert!(reserved.1 > 0);
    let taken = session.g.terms.lifecycle_probe_taken();
    let local = session.g.rooms.load(Relaxed);
    assert_eq!(local, hand.room);
    let mut replacement = hand.m.another(hand.room).expect("ordinary healthy replacement has room");
    assert_eq!(replacement.with(|m| m.pen.lifecycle_probe_snapshot()), reserved);
    assert_eq!(hand.m.with(|m| m.pen.lifecycle_probe_snapshot()), (false, 0));
    assert_eq!(session.g.terms.lifecycle_probe_taken(), taken);
    assert_eq!(session.g.rooms.load(Relaxed), 2 * local);
    drop(std::mem::replace(&mut hand.m, replacement));
    assert_eq!(session.g.rooms.load(Relaxed), local);
    println!("healthy_swap wire_yes=2 reused_owner=true shared_taken_preserved={} moved_pen_reserved={} old_room={} peak_room={} post_drop_room={}",
        taken, reserved.1, local, 2 * local, local);
}
