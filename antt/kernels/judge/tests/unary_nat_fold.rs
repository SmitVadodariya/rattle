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
