# Standalone Wasm checkpoints and integration boundary (K20–K24)

These experiments consume actual typed Stage 5 Rattle MIR and separately verified native reference runs. They are on an experimental fork branch, not a supported compiler target. A pass on one representation does not prove its neighbors.

| Checkpoint | Verified capability | Boundary |
| --- | --- | --- |
| [K20](../../k20/evidence/README.md) | Exact unchanged 040 whole program in one Wasm/WASI module; original iterator, concrete Drop, arithmetic and buffered stdout; native original and seed-mutant match. | Fixture-specific stitched source-derived backend; not a compiler CLI target or thread-safe runtime. |
| [K21](../../k21/evidence/README.md) | Unchanged upstream raw alias case uses live initialized byte storage; addr/with_addr zero displacement observed. | No arbitrary pointer arithmetic, escape, forged roots or general byte offsets. |
| [K22](../../k22/evidence/README.md) | Complete unchanged upstream cross-crate byte-only record, bounded raw u8 view and actual structured loop; private producer-byte mutation changes observed result. | No raw aggregate view of padded or partly initialized types. |
| [K23](../../k23/evidence/README.md) | Complete unchanged mixed u8/u128 value and separate compiled 128-bit helpers; measured 32-byte extent, 16-byte alignment. | No padding reads, aggregate FFI, or alignment beyond the verified local layout. |
| [K24](README.md) | Unchanged upstream proved::reset through compiler-generated borrowed call in an observation harness, with real 64-byte physical Wasm placement. | No claim for its broader sibling addresses program, by-value FFI or arbitrary over-alignment. |

**Next engineering work should consolidate rather than redo these demonstrations.** Define a versioned target-independent MIR handoff with architecture-checked namespace, emit a machine-readable complete subset/admission manifest, and have an opt-in WASI compiler path consume it. Feed all five pinned gates as regression suites, with exact native witnesses, then assess integration points for general calling convention, layout/projection and initialization, Drop, target lowerer, standard runtime/syscalls, and rejection of unsupported inputs. The current native production layout crate and proof-coupled x86-64 binary emission remain separate; do not silently run those rules as Wasm geometry or claim verified proofs from differential tests. Aggregate FFI, dynamic trait calls, real allocator/TLS/thread work, and project-wide target/runtime support remain distinct acceptance gates.
