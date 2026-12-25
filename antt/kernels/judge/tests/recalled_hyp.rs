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
