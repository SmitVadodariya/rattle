// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! Sessions and doors as hosts open them. Worth running under `ulimit -v` too.

use antt_judge::Kernel;

/// Whether Type 0 and Type 0 are one type, within 1 MiB.
const FRAME: [u8; 15] = [99, 0x80, 0x80, 0x40, 5, 1, 4, 0, 0, 0, 0, 0, 1, 0, 0];

#[test]
#[cfg(not(target_os = "windows"))]
fn many_sessions_are_open_at_once() {
    let mut answer = Vec::new();
    let open = Vec::from_iter((0..200).map(|_| Kernel::open()));
    for kernel in &open {
        answer.clear();
        assert!(kernel.connect().exchange(&FRAME, 0, &mut answer));
        assert_eq!(answer[0], 0);
    }
}

#[test]
fn sessions_and_doors_in_turn_use_nothing_up() {
    let mut answer = Vec::new();
    for _ in 0..1000 {
        let kernel = Kernel::open();
        for _ in 0..20 {
            answer.clear();
            assert!(kernel.connect().exchange(&FRAME, 0, &mut answer));
            assert_eq!(answer[0], 0);
        }
    }
}

/// Levels are interned per Door. Only the introducing frame carries level zero's payload.
#[test]
fn a_held_public_door_uses_the_known_level_on_subsequent_frames() {
    const KNOWN: [u8; 13] = [99, 0x80, 0x80, 0x40, 5, 1, 4, 0, 0, 0, 1, 0, 0];
    let k = Kernel::open();
    let mut held = k.connect();
    for f in [&FRAME[..], &KNOWN[..], &KNOWN[..]] {
        let mut answer = Vec::new();
        assert!(
            held.exchange(f, 0, &mut answer),
            "valid request {f:?}: {answer:?}"
        );
        assert_eq!(answer.first(), Some(&0));
    }
    // The same known-level bytes are incomplete on a fresh Door.
    let mut new = k.connect();
    let mut actual = Vec::new();
    assert!(!new.exchange(&KNOWN, 0, &mut actual));
    // Reusing first-use bytes on the retained Door was the original client bug.
    let mut duplicate = Vec::new();
    assert!(!held.exchange(&FRAME, 0, &mut duplicate));
}

mod common;

/// Replay the unmodified public shared-hypothesis fixture and a one-token counterexample.
#[test]
fn bounded_unrolling_accepts_the_original_but_rejects_a_changed_conclusion() {
    let original = include_str!("shared_hypothesis.core.antt");
    let tail = "→ P t (t)\nclaim =";
    assert_eq!(original.matches(tail).count(), 1);
    let wrong = original.replacen(tail, "→ P t (f)\nclaim =", 1);
    let probe = std::thread::Builder::new()
        .stack_size(16 << 20)
        .spawn(move || {
            for (name, source, expected) in
                [("original", original, 0), ("mutation", wrong.as_str(), 2)]
            {
                let answers = common::answers(source, 1 << 23, 1 << 28);
                let (last, prefix) = answers.split_last().unwrap();
                assert!(prefix.iter().all(|(_, verdict)| *verdict == 0));
                eprintln!(
                    "shared-hypothesis {name}: {} verdicts; claim={}",
                    answers.len(),
                    last.1
                );
                assert_eq!((last.0.as_str(), last.1), ("claim", expected));
            }
        })
        .unwrap();
    probe.join().unwrap();
}
