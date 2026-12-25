# Physical RV64: authentic signed K46 ABI, valid roots, and interpreter fault boundary

This independent physical RV64 gate reuses the corrected official K46 original compiler artifact [716c7f5d](https://github.com/SmitVadodariya/rattle/tree/716c7f5d571f9f81dc78665bd2dbccbce24d10f9/universal/research/k46/evidence/native.zip), SHA-256 5922dd4d213d7d6b0d7d1f967145d78a9542dbb5848b7b276153517fa7298179. Seven genuine source roots, the shared helper, source-only typed packets, packed MIR, original x86 binaries and official interpreter results are unmodified. The existing Wasm K47 target evidence remains separately at [162684cb](https://github.com/SmitVadodariya/rattle/tree/162684cb9b1a976f9adc2b0c4a3ec1f3b0e60b11/universal/research/k47/evidence). No repeated original compiler producer.

The new physical backend admits only the pinned source-only K46 signed scalar subset. There is a real signed ABI function `signedlib::mix(i8,i16)->i16`, original signed literals decoded from exact typed bit patterns, nested loops and actual checked arithmetic/width narrowing. All arithmetic is done in an explicit wide signed integer before checking finite target range, avoiding C signed overflow and implementation-defined lossy cast. The compiled C source includes actual typed control flow, signed compare, checked casts, strict addition/subtraction/multiplication and structured `Exit(1)`; unrelated locals/operations remain unsupported. Source-only packets are explicitly still marked target_authorized:false; this bounded independent physical experiment is not an upstream RV64 proof.

## Genuine outcomes on real hardware

| Original source | Original x86-64 status | Official interpreter | Checked RV64 physical result |
| --- | ---: | --- | --- |
| exact | 42 | returns 42 | returns 42 |
| swapped | 4 | returns 4 | returns 4 |
| wrong_high | 5 | returns 5 | returns 5 |
| narrow_neg | 43 | LossyCast at signedlib::mix [3,1] | SIGILL, typed fault LossyCast, actual -129 |
| narrow_pos | 43 | LossyCast at [3,1] | SIGILL, typed fault LossyCast, actual 128 |
| overflow_neg | 43 | Overflow at [5,2] | SIGILL, typed fault Overflow, actual -32769 |
| overflow_pos | 43 | Overflow at [5,2] | SIGILL, typed fault Overflow, actual 32768 |

**No claim of native x86 fault parity.** The original K46 archive reports native_fault_equivalence=FAIL because unproved native x64 returns normally. The invalid source inputs fault in the official interpreter and are outside the native IsSafe guarantee. Correctly guarded new physical RV64 implementation independently refuses these four cases at the actual typed site and emits a new diagnostic with actual computed value before intentional illegal instruction. This matches the interpreter's demonstrated fault category/site boundary, not the original native output bytes or OS mechanism. Primary valid images match original native/interpreter exit and original empty streams. Fault-image primary diagnostics are explicitly new target-adapter evidence, not reproduced x86 diagnostics.

Separate observer images capture signed helper entry/return values, loop heads, structured exits, and actual computed fault values. Valid roots exercise helper entries/returns 4866/1/4865, including signed i8/i16-width boundary values and negative signed values; actual overflow/narrowing cases enter the helper once and never return. Observer raw trace bytes match an independently enumerated source oracle. Parser refusals: five helper malformed packets, fourteen mutation classes per each of three valid roots, six classes per each of four fault roots. These controls are not additional source programs. Fourteen physical images represent seven independently compiled sources × primary/observer variants, not fourteen separate source programs.

The first candidate cross compile built all images but failed a conservative static count gate because GCC cloned the inner-loop first call (the original source has five direct sites while actual optimized machine code has six). The exact failure is retained in [FIRST-CROSS-FAILURE.md](FIRST-CROSS-FAILURE.md). The repaired checker verifies reviewed machine counts separately (five or six for valid loop roots, one for fault roots) and independently verifies full dynamic observer traces. The corrected compiler emitted six valid-root primary call instructions and five observer call instructions in each case; fault roots each retain one. No physical result claimed from first failed cross run.

## Receipts and provenance

- Repaired [candidate f53732b2](https://github.com/SmitVadodariya/rattle-rv64-native-check/tree/f53732b20f04a5599326118e3c29827d7e1cdf34/rv64-k46-signed) and both CI jobs [51840999685](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51840999685).
- `k46-signed-cross.zip` and `k46-signed-physical.zip` exact original GitHub artifact bytes; cross nested `original-k46.zip` retains all 175 original producer members. Source inputs, original and generated typed/ELF files, actual machine disassembly, per-case native/interpreter outcomes, physical board and raw traces are retained. `verify.py` is independent downloaded-archive audit; run using CROSS_SHA and PHYSICAL_SHA from readback.json. No archived executable need be executed to verify hashes/traces.
- First native original producer discrepancy archive and first target cross assertion failure are separate evidence, not erased. Main unchanged.

This extends concrete signed width/control/fault boundary evidence on physical RV64. It does not establish full compiler self-hosting, general integer ABI, general Rattle runtime, proof or behavior outside the seven actual original source cases. Next priority is genuine typed reference/lifetime or separate multidimensional call graph, rather than repeating this signed proof boundary.
