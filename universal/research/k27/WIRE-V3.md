# Sealed, copy-only MIR call closure (v3)

This experimental Windows-independent Wasm32 Preview 1 lane does not alter the original Rattle compiler or V1/V2. A linked reader uses the pinned native compiler's packed `Unit/Foreign` data, checked declarations and typed `Statement` and `Operand` enums. No debug dump, MIR pretty output or text round-trip enters admission.

## Trust and shape

- The runner compares upstream source SHA-256 values, uses the previously authenticated Stage 5 compiler, and captures the separately executed native x86-64 and official MIR interpreter results. The later job verifies the exported ZIP digest before opening it. A reviewed, separate manifest pins the compiler/archive, exporter source/binary receipts, each source, packed MIR, machine packet and both witnesses.
- The versioned header is specifically Wasm32 Preview 1, 32-bit, little-endian. Only fixed-width, pointer-free scalar slots and returns are admitted. The explicitly recorded formal mode is `copy_scalar`. Callee ItemId and exact argument arity/types are checked against the callee packet, as are the destination type and actual result. Every packet is reachable from the root. Indirect calls, unknown/foreign items, recursion, generic runtime arguments and unbound edges fail closed.
- In the admitted structured control flow, reading a local needs an initialized formal or a dominating assignment. Both reachable arms and all exits targeting a block are included in the intersection at joins. Calls cannot convey a reference or a storage capability; no code infers a lifetime from equal representation. Functions are compiled to separate relocatable Wasm objects. An independent executable check resolves the real numeric call instructions against the linker-generated function names and checks that the resulting direct edges match the manifest.
- The checked manifest is a Git-controlled acceptance configuration, not a public signature or proof about hostile compilers. This gate is intentionally bounded; source mutation and rejection-only records aren't independent original program benchmarks.

## Why borrow stays disabled

`mir::Function::parameters` is a `List<Ty>`. The packaged signature for the unchanged `proved::reset(line: &mut Line)` from the aligned K24 fixture is just `NonNull`; the erased formal doesn't prove referent layout, exclusive vs shared access, initialization, scope, or non-escape. The official exporter rejects that real unchanged packet before emitting any output. A viable next protocol must obtain a checked capability from before erasure or a source-derived independently verified ownership proof, bind that authority to callee ItemId/packed input and target layout, and prove caller live/in-bounds provenance plus return/unwind effects. Do not infer `&mut` from pointer bits or from a callee writing through a pointer.

No general Rattle trampoline, native ARM64/RV64 backend, FFI, dynamic calls, by-reference result or whole-compiler proof is established by this slice.
