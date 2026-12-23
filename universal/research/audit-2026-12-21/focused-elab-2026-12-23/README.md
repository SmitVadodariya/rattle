# Rattle Linux elaborator: focused verdict recovery (2026-12-23)
This review is a native Linux x86-64 experiment on original source [0cc1c6e5](https://github.com/SmitVadodariya/rattle/commit/0cc1c6e5dd5f5d5f000fd465bf9b263d3626aaaa). A previous restoration readback listed five sought tests absent from the recovered executable, awarding none a pass. This run compiled the three functional/complexity checks below against the original pinned source, checked each name against the actual roster, and ran each alone with --exact and one test thread. It did not rerun or certify the complete elaborator suite.
## Outcomes
| Exact selector | Verdict | Process exit | Wall seconds |
|---|---:|---:|---:|
| tests::entry::a_host_may_ask_for_no_derived_definitions | passed | 0 | 1.423 |
| tests::lower::plain_binders_cost_steps | passed | 0 | 0.166 |
| tests::elab::nested_arguments_are_linear | passed | 0 | 2.617 |

New passing verdicts: **3/3**. Remaining from the original five-case receipt:
- tests::elab::flat_text_that_nests_deep_is_refused_or_read_never_overflowed
- tests::entry::a_group_too_deep_for_the_stack_has_no_key

## What was actually checked
- Host configuration: the original mixture of observations for registries created with or without derived definitions, including the matching record behavior.
- Binder accounting: a body of 300 ordinary binders is admitted and charges at least 1,200 steps under the original test budget.
- Complexity: the original 50,000-level nested constructor/application and 20,000-level named-argument inputs must type-check and stay within both upstream CPU-time assertions (20 seconds each).
- The source was pinned and reviewed before locally guarding unrelated direct test declarations; no selected test assertion, test input size, claimed time threshold, implementation body or judge resource cap was relaxed. Cargo used the committed default test profile, locked dependencies and nightly-2026-08-15 (rustc d453bdd8f). The focused runtime listed 76 descriptors altogether; unselected descriptors are not reported as passed.
- **Scope:** no result here implies a full compiler theorem, a full standard-profile suite, a Windows judge result, or a RISC-V port.

## Reproducible evidence
Original source and executable digests were recorded independently of filenames:
- [nested_arguments_are_linear](https://github.com/SmitVadodariya/rattle/blob/0cc1c6e5dd5f5d5f000fd465bf9b263d3626aaaa/antt/crates/antt-elab/src/tests/elab.rs#L2297)
- [a_host_may_ask_for_no_derived_definitions](https://github.com/SmitVadodariya/rattle/blob/0cc1c6e5dd5f5d5f000fd465bf9b263d3626aaaa/antt/crates/antt-elab/src/tests/entry.rs#L5316)
- [plain_binders_cost_steps](https://github.com/SmitVadodariya/rattle/blob/0cc1c6e5dd5f5d5f000fd465bf9b263d3626aaaa/antt/crates/antt-elab/src/tests/lower.rs#L6554)
- Exact executable SHA-256: db24b42c4dd629d10113ab695ab7ec03de619d2120004bf4c7e78d70d1ff6bce.
- Prior five-case receipt SHA-256: b862da5b970ab001c113bfea7d59a4bf7eb95710632314c211e52abe06807a8e.
- Original inventory archive SHA-256: e43062782fd192c9589a169b8929f15310f83fc5e8fa10e994dc603de292a722.
- Owner-held evidence ZIP SHA-256: a8180787502ec31212b39ae5ff8fc15010ffbc7da56c2c7d726af2edb36490de. It retains the actual focused executable, checked inputs and generator, original source, roster, commands, stdout/stderr, process exits and timing, manifest, and checker. The executable and local logs aren't published here.
- Derived primary fixture bytes were reproduced deterministically from the original Rust generators; these are not historical memory dumps. Intermediate record buffers computed inside the host test remain covered by the original assertions, not separately captured.
| Fixture | Bytes | SHA-256 |
|---|---:|---|
| binders.antd | 5919 | 27cdb8096a33191720aa75728dd20f83fe3652da4e9f93f88d7f6b5107087e5d |
| host.antd | 824 | c76e3173d20cc06aa41097546c6b59eb9d1f4536f2bd08ff58ffe9bf7c2d6fe2 |
| nested-explicit.antd | 550201 | eab675950bfa6ca911e719f0c43c8a050e1c97033c4c33a6e60671227a1c3e15 |
| nested-named.antd | 280187 | 1f18c9307a051fbc4941a67f6e47c58d9aecfc6f94846001c6e0e7ddfe0162e5 |
## Receipt checker
The standalone checker supplements the adjacent general evidence-envelope validator by checking Rust libtest semantics (one exact named positive result; expected argv and executable; no swallowed zero-test runs; pinned sources). For full-file identity, pass --binary; without it the checker deliberately reports binary_rehashed=false. It does not certify who produced a receipt. Requires Python 3.11+.
    python check_exact_rust_evidence.py /path/to/evidence --binary /path/to/test-binary
    python -m unittest discover -v
13 checker-specific tests pass, including rejection of absent, duplicate, wrong-name, ignored, empty and timeout receipts, altered input, and a substituted executable. Real archive check: {"binary_rehashed": true, "scope": "focused cases only", "verified_exact_passes": 3}.
