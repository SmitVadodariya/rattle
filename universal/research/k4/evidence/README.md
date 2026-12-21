# K4: original typed iterator evidence and independent native ARM64 capture

These are **two different** results: the typed iterator was inspected but not executed on ARM64; the unchanged original scalar body **was** executed there. The native bootstrap remains unchanged.

## Real source, no inferred target offsets

[The original Core iterator archive](https://github.com/SmitVadodariya/rattle/actions/runs/50610167953/artifacts/17358819110) and [original typed transition wrapper](https://github.com/SmitVadodariya/rattle/actions/runs/50615517825/artifacts/17361667165) were verified by archive **and** inner content digest. The offline, read-only versioned extractor reads the type terms from the actual original item's MIR dump and the concrete instantiation from its caller, not handwritten target field geometry. [Inspect the resulting JSON](./prelayout.json).

The fully resolved branch has `IntoIter<u32,7> → Window<u32,7> → (usize, usize, [Slot<u32>; 7])`. Each array element is a `Slot<u32>` whose representation contains one `MaybeUninit<u32>`. The source invariants specify a full interval `start..end`; the binary representation does **not** carry a tested Boolean "full" bit. The extractor follows the two root loads, the update of the first bound, and the element address in the actual original Core body. It verifies the direct `Slot::take_whole` primitive and resolves the zero- and one-payload result variants. It rejected four source changes independently of the outer input digest: different bound, different entry identity, different Window field type, wrong move primitive. Both the local pass and the hosted pass succeeded. [Source contract](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/core/src/array/iter.rt) · [Slot move](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/core/src/slot.rt#L88-L105).

This is a pre-layout evidence projection, **not** an in-compiler observer, formal ownership proof, layout authority, general generic resolver, WASM iterator, or full non-x86 040 entry. The selector admits only the pinned dump and single specialization. Byte offsets and target ABI are explicitly null.

## Live ARM64 operands; raw data saved

[Passing run 50729748071, job 156540662107](https://github.com/SmitVadodariya/rattle/actions/runs/50729748071/job/156540662107), commit `b70578556466fcf433d1cd328626cdd46538d76e`. The runner was standard `ubuntu-24.04-arm`: ARM64 native ISA, Microsoft virtualization reported, **not** a bare-metal board claim. [Failed precursor](https://github.com/SmitVadodariya/rattle/actions/runs/50729683736) stopped at a GCC formatting warning; braces fixed the source under unchanged `-Wall -Werror`.

[Raw hardware-counter samples (CSV)](./samples.csv) · [Machine result](./arm64.json) · [Runner artifact](https://github.com/SmitVadodariya/rattle/actions/runs/50729748071/artifacts/17407672449). The original MIR-derived two-call assembly from [L2](https://github.com/SmitVadodariya/rattle/actions/runs/50607236222/artifacts/17358691187) was checked by digest, relinked with a sampling driver and run directly. Each operand pair is the low 32 bits of the architected virtual timer before a brief sleep and the low 32 bits of the measured delta (not synthetic pseudorandom inputs). Independent Python arithmetic checked every output modulo 2^32. 256 actual captures, 256 matches, zero mismatches, 135 distinct deltas, 1 GHz reported counter frequency. Sleep durations and raw counter values will differ across reruns. This is not a performance benchmark, application input distribution, or proof.

Exact artifact ZIP: 9,065 bytes, SHA-256 `6d31768880e28676da0766ea86645a55c316305d70c97e593df3e4f93698e0f5`; CSV SHA-256 `c4bdab702fcea4b2d66be47547da5ab3c0a01c6d626f415f7972f43aee9e0b5d`. The ZIP was independently downloaded after Actions finished, its digest and member set rechecked, and all 256 results independently recomputed from the original full-width before/after observations. No runner credentials or individual identifiers are included.

## Next dependency

Derive numeric WASM32 offsets and stride from an explicit Rattle target-scoped layout authority; a C or Rust surrogate with guessed repr cannot establish Rattle's private layout. Then validate the original move plus actual cleanup, including partial consumption and exhaustion. No RV64 hardware was involved in this capture; prior QEMU passes remain labeled as emulation.
