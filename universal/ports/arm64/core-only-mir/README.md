# Native ARM64 Rattle reference, bounded Core-only MIR

The native Linux ARM64 and x86-64 host runs use the pinned Rust toolchain and upstream locked AnTT CLI, then the upstream Stage 0 syntax and name-resolution drivers with the actual Rattle Core crate. Two positive cases lower a typed branch/call and a module import/call. Two syntax-valid negative controls exercise an unresolved name and a mismatched return type. The test invokes the genuine `translate_batch` operation, checks typed code emission and genuine rejection records, and compares exact frontend outputs independently across hosts.

The derived driver is provenance-checked. It stops before assembly or linking and never invokes the backend proof; it only computes selected frontend records and never emits or executes an unproved executable. No Std crate is in the manifest. The reference's target assumptions remain the upstream ones; this test is about the **host**, not general ARM64 target lowering, native Rattle execution, self-hosting or the compiler proof.

The bounded receipt saves exact fixtures, parse records, named Core digest, MIR records and input manifest. The separate CI work checkpoint retains the actual completed Core/app modules and logs, for a fresh isolated replay only with identical inputs and the same upstream pin. The workflow uses public free standard runners and needs no external services, emulation, upstream writes or production edits.

Local native replay from the checkout root: `RUNNER_TEMP="$(mktemp -d)" bash universal/ports/arm64/core-only-mir/run.sh "$(uname -m)"`. Use a fresh checkout; the runner only stages generated scratch files.
