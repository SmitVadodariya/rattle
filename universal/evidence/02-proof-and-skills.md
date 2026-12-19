# Evidence boundaries, first lesson and practice for this fork

Status: source-reading audit, not a newly executed theorem. Scope: Rattle/AnTT as published at upstream `3237c1496bb7566637d2bacf51c67d8c984d4e56`. No global agent settings were changed.

| Question | Evidence to request | What doesn't follow |
|---|---|---|
| Was the proof-assistant tool built using the expected recipe? | Exact revision, pinned Rust toolchain, musl target, successful [bootstrap step zero](../../rattle/bootstrap/steps.sh), executable hash | Not a Rattle compiler, theorem check, or independent reproducibility by itself |
| Did the compiler self-host? | [Bootstrap](../../rattle/bootstrap.sh) exits successfully; the two final optimized stage directories compare byte for byte | A compiler can repeat the same mistake. Equality alone establishes no semantic theorem. |
| Does an executable satisfy a stated behavior on a target? | Check the exact MIR, preconditions, claim, matching target model and [backend refinement](../../rattle/compiler/backend/refinement/README.md); use the [independent recheck procedure](../../rattle/bootstrap/recheck/README.md) | Not the correctness of surface-source lowering, exact hardware equivalence, wall-clock timing, or arbitrary foreign-code behavior. |
| Does a program port to WASM? | A specified WASM subset and execution semantics, including traps and imports, a checked lowering, and differential test results distinct from the theorem | A Rust host tool running on WASM is not Rattle emitting verified WASM. No new target exists here yet. |

## Two practices adopted for this project

1. From the [AnTT authoring guide](../../skills/antt/SKILL.md): develop a small named goal, read its actual type, and finish with a clean check with no holes. Keep progress output separate from verdicts. Record any allowed axioms, native extensions and cache provenance.
2. From the [Rattle authoring guide](../../skills/rattle/SKILL.md): write the desired behavioral specification first. State loop invariants and caller-visible contracts before adding proof lemmas. A development target can enumerate remaining goals; it is not a successful proof build.

## Independent acceptance for a baseline demonstration

Use a benign fixture such as the upstream byte-copying [cat claim](../../rattle/bootstrap/recheck/claims/cat.antt). Check program exit code and exact bytes for empty, text and binary input; exercise the stack test separately. Review the exact property and scope. The demo run does not prove correctness. Keep any limitations explicit.

For the full independent compiler verdict, upstream's [recheck instructions](../../rattle/bootstrap/recheck/README.md) estimate about **33 GB** for the final step with the normal kernel, and about **41 GB** with both kernels. Plan capacity separately from the 32 GiB bootstrap and 100 GB full-test disk recommendation. Use isolated compute with no credentials, and keep evidence without untrusted shared caches. Do not label a host "ready for everything" just because it can compile AnTT.

## Teach-back

Suppose a compiler rebuilds itself twice and you get byte-for-byte identical binaries. Is that sufficient to show that its output preserves a source program's meaning? **No.** Equality compares two outputs, not either output to the intended semantics. You need a stated property, an explicit model of execution, and a checked argument connecting them. For a future WASM backend, a theorem about x86/Linux is not the target model you need.
