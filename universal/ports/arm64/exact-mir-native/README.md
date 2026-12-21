# Exact Core MIR to native AArch64 (bounded experiment)

This gate consumes the unchanged, independently read-back MIR of the two real Core-only Rattle programs. It does not rerun or replace the frontend, typechecker, or semantic evaluator. It compares both original receipt ZIPs and pins the complete input archives and MIR byte strings. The ARM64 runner lowers those input bytes to AArch64 assembly; its native GNU toolchain assembles and links the code to a minimal C ABI recorder. The recorder merely supplies exhaustive arguments and captures raw return bytes; it implements no test function or expected value. Every result is compared byte for byte with a Python oracle based on the original Rattle source.

| Covered for this gate | Not claimed |
| --- | --- |
| Two source-derived entry functions and two linked internal helpers | General ARM64 backend or lifting x86 machine code |
| AAPCS64 scalar arguments and returns, fixed one-byte local storage, conditional branches, structured block/exit, direct local call | Rattle production object ABI, dynamic dispatch, pointer values crossing lifetimes, general aggregates or layout, loops or Rattle Std |
| All 131,072 bool/u8/u8 tuples, 256 one-byte helper calls, and both no-argument entries per executable | Arbitrary programs, full formal correctness, or bare-metal hardware attestation |
| One deliberately changed MIR bool alters exactly one of the measured outputs; two original invalid programs and seven structural/typing variants are not emitted | Emulating model-only fuel or missing-function outcomes as target machine events |

Materialized stack slots and control labels derive from each accepted typed instruction. Read-before-write, out-of-scope pointers, non-admitted calls and unsupported forms refuse the whole input rather than emitting partial code. The published compiler-checker evidence for the original input remains separate; the changed MIR is only an admission/runtime sensitivity test, not a recompiled Rattle source or a new typechecker result.

Run from the checkout with `python3 universal/ports/arm64/exact-mir-native/verify.py` on native Linux AArch64 with GNU GCC/binutils. Nothing invokes a foreign architecture emulator. CPU and toolchain versions, exact originals, mutation/refusals, expected and observed raw bytes, assembly, ELF, disassembly, command strings, stdout/stderr/status and hashes are kept together in the Actions artifact. No acceptance is claimed by this source note alone.
