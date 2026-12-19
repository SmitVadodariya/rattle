# Project conversation recovery — 2026-12-19

Status: reconstructed engineering history, not a verbatim transcript. Scope: Rattle Universal only. Public repository: exclude unrelated personal conversations, credentials and private metadata. Full original transcript requires an export supplied by the owner.

## Decisions and instructions
Study upstream anthropics/rattle, adopt independent proof checking and mastery-based learning, identify contributions and portability work. Upstream research preview does not accept contributions; use independent fork. Target x86-64 baseline, WASM32 and RV64 first, ARM64 next; distinguish compiler host portability from target code generation. Thor owns implementation/bootstrap; independent research owns architecture, correctness and testing. GitHub is shared source of truth. Continue engineering before lessons, and resolve past blockers alongside new work. Preserve source, evidence, failures, assumptions and handoffs. Latest user instruction (verbatim): "Continue further and also maintain all chat data in full on github. See past data too from our chat till now"

## Recovered chronological milestones
001: target architecture and semantic preservation proposal; independent gates; WASM core, WasmCert, CompCert, Sail references.
002: threat model, trusted frontend, AnTT, x86/Linux model, cache risks, dual kernel recheck, restricted initial WASM scope.
003: target-parameterized MIR and behavior semantics; 196971 i32 arithmetic checks.
004: 491575 i32 division/remainder/shift checks, 1064 traps.
005: memory provenance and WASM bounds contrast; 65541 loads.
006: 131084 store/growth checks.
007: 774563 control/conversion/comparison checks.
008: 899197 i64 checks.
009: 64000 randomized differential interpreter comparisons.
010–011: mutation analysis; 948 distinguishable mutations, 52 idempotent equivalents.
012: recursive calls and indirect call traps.
013: RV64M division/remainder, 17952 checks.
014: RV64I ALU, branches, memory, array sum.
015: ARM64 arithmetic cross-check, 16912 cases.
016–017: ARM64/RV64/WASM signed array sum, 1028 cases each; initially local scripts later committed.
018: nine-argument recursive ABI, 780 runs, 12 negative controls.
019: QEMU ELF ABI replay, six cases per architecture.
020: float extrema mismatch with direct WASM lowering, conditional alternative.
021: provenance reconstruction, 2840 checks plus lifetime cases.
022: SIMD masks and wrapping addition.
023: AnTT trust review and Thor status.
024: 1028 array sums per ARM64/RV64 under QEMU, 544832 bytes each.
025: 21792 exact rational floating-point comparisons; three detected mutants.
026: combined CI evidence and scope.
027–028: bounded SC and TSO models, store forwarding.
029: CAS race model and split check/store counterexample.
030: WASM atomics, 252 value cases and eight traps.
031–032: four-worker contention and independent trace replay.
033: cross-target atomic CAS/fetch-add, 256 rows per target.
034: message passing ordering model and instruction checks.
035: concurrent C11 message passing under native x86 and QEMU.
036: vector arithmetic lengths 0–65, NEON, WASM, RVV VLEN128/256/512.
037: native ARM Neoverse-V3 replay, 3 stale relaxed reads, zero paired release/acquire stale reads in 655360 slots per mode; not a proof. All three CI jobs passed. Archive: https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50462323954-1

## Learning
Digital logic, full adder, exhaustive 8-bit addition (65536 pairs, mutant 32768 mismatches), CMOS/NAND/De Morgan; next sequential logic. User prioritized engineering.

## Open work
Full bootstrap and dual-kernel recheck; stage-one first attempt timed out after 60 minutes, extended trial reported underway but verify independently. Native RV64, architecture-specific memory models, actual Rattle source/MIR/executable integration, target backend proofs. No new backend certified.

## Archival policy
Append dated project-only conversation records with exact wording when available, otherwise label reconstruction. Link original code and evidence via ../RESEARCH-INDEX.md. Keep raw transcript separate from public engineering records; owner must provide export and confirm appropriate destination. No automatic access to future chat messages from GitHub Actions. Never claim full historical coverage until reconciled against an original export.

## Continuation: 038–039
User: "Continue" (after milestone 038).
038 bounded tail coverage: 65,600 configurations, 60,707 unsafe full-tail variants; CI passed https://github.com/SmitVadodariya/rattle/actions/runs/50462984091.
039 scalar modular oracle: 65,585 cases, 65,571 distinguish omitted b*b; independently executed equivalent JS checks. Source commit fdef19996c4884c60a077352b7b2c5900ddff9d4. CI not yet confirmed. No Rattle compiler output tested. Stage 0 passed and stage 1 still running in extended trial 50461026539 at check time. Next: obtain actual Rattle source fixture and compile/recheck when bootstrap permits. This entry is a reconstructed engineering record, not a full transcript.

## Continuation 040
User: "Continue". 039 CI passed (50463110872). Read upstream rattle/README.md and docs/GUIDE.md. Added candidate Rust-dialect Rattle fixture under universal/fixtures/scalar and Bazel rule; must copy into Rattle Bazel workspace before build. 040 comparator independently generates 65,585 expected decimal rows and rejects changed, missing or extra rows. Run node universal/research/040-compare-scalar.cjs OUTPUT after actual execution. Candidate source and comparator not yet validated by Rattle; no proof or MIR claim. No changes to Thor branches. Raw transcript remains unavailable.

## Continuation 041
User: "Continue further". 040 CI passed (50463409424); extended stage-one trial still running. Added scalar CONTRACT.md with modular congruence argument, candidate total function, explicit no-new-axioms gate and separate IO harness. No compiler or AnTT execution claimed. Next verify library contracts and run actual fixture when toolchain available.

## Continuation 042
User: "Continue". Reviewed core README and proving statements README; integer arithmetic exact contracts documented, exact wrapping_mul implementation not located (candidate num/mod.rt path returned 404). Extended stage-one trial still running. Exhaustive reduced-width modular checks widths 1–8: 87380 cases, 81530 omitted-term negative cases. Equivalent checks executed locally; new fixture CI pending. Not a machine-checked theorem. Next locate actual arithmetic source and execute compiler fixture.
