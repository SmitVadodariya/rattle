# Bounded WebAssembly seam from genuine Rattle MIR

[Completed CI](https://github.com/SmitVadodariya/rattle/actions/runs/50604341251/job/156146168509) used the Stage 5 compiler at [432ec676](https://github.com/SmitVadodariya/rattle/commit/432ec67669be93153af8977efc2d0287d124f16a). It compiled the native reader and generated a new crate's real MIR. The reader consumes the official typed `(Unit, Foreign)` object format, rather than matching source text or replacing the compiled artifact with a manually written WASM example.

The original milestone 040 compiled to native x86-64, but **its actual MIR was rejected here** with an unsupported `Call` statement. The experimental seam accepts only typed, straight-line u32 copies, wrapping arithmetic, AND/XOR and a return. Every used local must have the corresponding actual MIR type; unused compiler temporary slots convey no semantics. The emitter rejects uninitialized or unavailable locals. The companion source produced these operations: `xor 2 l0 l1` followed by `return l2`.

| Evidence | SHA-256 |
| --- | --- |
| Compiler-generated companion MIR, 3,173 bytes | `e05182069a82ce07f5d1a5175835772c83c731665d91c930bce8c8fbe1880f35` |
| Import-free and start-free WASM module, 50 bytes | `8fe2ad11d82aaa497f9b321fdcedf3f17eb78bd44491dcb1f3ddd82652baf4ec` |
| Independent oracle, native x86-64 output, and WASM output; all 65,585 lines and 704,028 bytes identical | `330b071822505abc57d2f7ea75a463c6e24426597a7fe732df3ed20e495a91a4` |
| [Actions artifact 17356952268](https://github.com/SmitVadodariya/rattle/actions/runs/50604341251/artifacts/17356952268), 1,296,451 bytes | `62d007dab8220f37ebeca36d21815e9721d2f95b6d6a48b51f7d6ffc32f22b26` |

A changed decoded instruction changed WASM output. The emitter rejected an invalid local, unsupported operation, and misplaced return, and the typed source reader rejected the unrelated `main` function. The archive was independently downloaded and all three output bodies compared, not just metadata.

This is a narrow semantic bridge tested on one admitted function, not a full WASM backend, WASM 040 support, a compiler port to WASM, memory/control-flow lowering, or a checked refinement proof. No release, main, or upstream mutation.
