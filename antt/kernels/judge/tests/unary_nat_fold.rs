// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0
//! Bounded genuine typed source differential for ordinary case memo reuse.
//! Different methods and captured values must not meet; known yes/no verdicts
//! are checked in both normal lowering and the independent plain evaluator.
mod common;

#[test]
fn distinct_case_methods_and_captures_keep_their_exact_typed_results() {
    let below = include_str!("long_runs.core.antt").split("\n\n-- ").next().expect("native declarations");
    let source = below.to_string() + r#"

data Chain : Type 0 where
  stop : Chain
  more : B → Chain → Chain

nest : N → Chain
nest = λ n. elim N {0} (λ _. Chain) stop (λ _ h. more tt h) n

size_a : Chain → N
size_a = λ c. elim Chain {0} (λ _. N) zero (λ _ _ h. suc h) c

size_b : Chain → N
size_b = λ c. elim Chain {0} (λ _. N) zero (λ _ _ h. suc (suc h)) c

score : Chain → N
score = λ c. elim Chain {0} (λ _. N) zero (λ _ tail h. plus (plus (size_a tail) (size_b tail)) h) c

offset_size : N → Chain → N
offset_size = λ start c. elim Chain {0} (λ _. N) start (λ _ _ h. suc h) c

yes_a : Path N (size_a (nest (\nat 129))) (\nat 129)
yes_a = ⟨_⟩ \nat 129

yes_b : Path N (size_b (nest (\nat 129))) (\nat 258)
yes_b = ⟨_⟩ \nat 258

yes_score : Path N (score (nest (\nat 129))) (\nat 24768)
yes_score = ⟨_⟩ \nat 24768

no_score : Path N (score (nest (\nat 129))) (\nat 24769)
no_score = ⟨_⟩ \nat 24769

yes_offsets : Path N (plus (offset_size (\nat 7) (nest (\nat 129))) (offset_size (\nat 11) (nest (\nat 129)))) (\nat 276)
yes_offsets = ⟨_⟩ \nat 276

no_offsets : Path N (plus (offset_size (\nat 7) (nest (\nat 129))) (offset_size (\nat 11) (nest (\nat 129)))) (\nat 277)
no_offsets = ⟨_⟩ \nat 277
"#;
    let ask = move || {
        let all = common::answers(&source, 1 << 25, 1 << 28);
        let mut checked = 0usize;
        for (name, result) in all {
            let want = if name.starts_with("no_") { 2 } else { 0 };
            assert_eq!(result, want, "{name}");
            if name.starts_with("yes_") || name.starts_with("no_") {
                checked += 1;
            }
        }
        assert_eq!(checked, 6);
    };
    std::thread::Builder::new().stack_size(1 << 28).spawn(ask)
        .expect("native test worker").join().expect("typed verdicts");
}


#[test]
fn unary_nat_fold_accepts_only_exact_typed_hypothesis_shape() {
    let below = include_str!("long_runs.core.antt").split("\n\n-- ").next().expect("native declarations");
    let source = below.to_string() + r#"

data Spine : Type 0 where
  end_s : Spine
  step_s : Spine → Spine

build_s : N → Spine
build_s = λ n. elim N {0} (λ _. Spine) end_s (λ _ h. step_s h) n

count_s : Spine → N
count_s = λ c. elim Spine {0} (λ _. N) zero (λ _ h. suc (suc h)) c

count_four : Spine → N
count_four = λ c. elim Spine {0} (λ _. N) zero (λ _ h. suc (suc (suc (suc h)))) c

sum_s : Spine → N
sum_s = λ c. elim Spine {0} (λ _. N) zero (λ tail h. plus (count_s tail) h) c

from_s : N → Spine → N
from_s = λ start c. elim Spine {0} (λ _. N) start (λ _ h. suc (suc h)) c

skip : N → N
skip = λ n. elim N {0} (λ _. N) zero (λ i _. suc (suc i)) n

yes_count : Path N (count_s (build_s (\nat 257))) (\nat 514)
yes_count = ⟨_⟩ \nat 514

yes_four : Path N (count_four (build_s (\nat 257))) (\nat 1028)
yes_four = ⟨_⟩ \nat 1028

yes_total : Path N (sum_s (build_s (\nat 257))) (\nat 65792)
yes_total = ⟨_⟩ \nat 65792

no_total : Path N (sum_s (build_s (\nat 257))) (\nat 65793)
no_total = ⟨_⟩ \nat 65793

yes_captured : Path N (from_s (\nat 7) (build_s (\nat 257))) (\nat 521)
yes_captured = ⟨_⟩ \nat 521

yes_raw_field : Path N (skip (\nat 129)) (\nat 130)
yes_raw_field = ⟨_⟩ \nat 130
"#;
    let ask = move || {
        let all = common::answers(&source, 1 << 25, 1 << 28);
        let mut checked = 0usize;
        for (name, result) in all {
            let want = if name.starts_with("no_") { 2 } else { 0 };
            assert_eq!(result, want, "{name}");
            if name.starts_with("yes_") || name.starts_with("no_") {
                checked += 1;
            }
        }
        assert_eq!(checked, 6);
    };
    std::thread::Builder::new().stack_size(1 << 28).spawn(ask)
        .expect("native test worker").join().expect("typed verdicts");
}


/// Separate source program, no fixed syntax identifiers, sizes or cached result
/// from the original Tails harness. The subtraction, changed hypothesis body,
/// and captured-base cases must not be recognized as closed additive folds.
#[test]
fn right_fold_on_actual_operands_preserves_contrary_and_fallback_verdicts() {
    let below = include_str!("long_runs.core.antt").split("\n\n-- ").next().unwrap();
    let source = below.to_owned() + r#"

data Rope : Type 0 where
  empty : Rope
  link : Rope → Rope

rope : N → Rope
rope = λ n. elim N {0} (λ _. Rope) empty (λ _ r. link r) n

extent : Rope → N
extent = λ t. elim Rope {0} (λ _. N) zero (λ _ r. suc r) t

ticks : Rope → N
ticks = λ t. elim Rope {0} (λ _. N) zero (λ tail h. plus (suc (extent tail)) h) t

difference : Rope → N
difference = λ t. elim Rope {0} (λ _. N) zero (λ tail h. minus (suc (extent tail)) h) t

twice_hyp : Rope → N
twice_hyp = λ t. elim Rope {0} (λ _. N) zero (λ tail h. plus (suc h) h) t

carry : N → Rope → N
carry = λ start t. elim Rope {0} (λ _. N) start (λ tail h. plus (suc (extent tail)) h) t

yes_empty : Path N (ticks empty) zero
yes_empty = ⟨_⟩ zero

yes_arbitrary : Path N (ticks (rope (\nat 93))) (\nat 4371)
yes_arbitrary = ⟨_⟩ \nat 4371

no_arbitrary : Path N (ticks (rope (\nat 93))) (\nat 4370)
no_arbitrary = ⟨_⟩ \nat 4370

yes_minus : Path N (difference (rope (\nat 6))) (\nat 3)
yes_minus = ⟨_⟩ \nat 3

no_minus : Path N (difference (rope (\nat 6))) (\nat 21)
no_minus = ⟨_⟩ \nat 21

yes_twice : Path N (twice_hyp (rope (\nat 6))) (\nat 63)
yes_twice = ⟨_⟩ \nat 63

yes_carry : Path N (carry (\nat 11) (rope (\nat 6))) (\nat 32)
yes_carry = ⟨_⟩ \nat 32

sealed token : Sub N [Υ υa ↦ \nat 7]

fee : Rope → N
fee = λ _. token

sum_fee : Rope → N
sum_fee = λ t. elim Rope {0} (λ _. N) zero (λ tail h. plus (fee tail) h) t

yes_held_fee : [Υ υa] → Path N (sum_fee (rope (\nat 6))) (\nat 42)
yes_held_fee = λ [Υ υa]. ⟨_⟩ \nat 42

no_leaked_fee : Path N (sum_fee (rope (\nat 6))) (\nat 42)
no_leaked_fee = ⟨_⟩ \nat 42

yes_empty_fee : Path N (sum_fee empty) zero
yes_empty_fee = ⟨_⟩ zero
"#;
    let ask = move || {
        let answers = common::answers(&source, 1 << 25, 1 << 28);
        let mut checked = 0;
        for (name, result) in answers {
            let want = if name.starts_with("no_") { 2 } else { 0 };
            assert_eq!(result, want, "{name}");
            if name.starts_with("no_") || name.starts_with("yes_") { checked += 1; }
        }
        assert_eq!(checked, 10);
    };
    std::thread::Builder::new().stack_size(1 << 28).spawn(ask)
        .expect("native test worker").join().expect("typed verdicts");
}
