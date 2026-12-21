# K5: upstream formal target-layout queries on the original iterator types

[Accepted job 156544320618](https://github.com/SmitVadodariya/rattle/actions/runs/50730905605/job/156544320618), [run artifact](https://github.com/SmitVadodariya/rattle/actions/runs/50730905605/artifacts/17409235197), [source revision](https://github.com/SmitVadodariya/rattle/commit/03fc2a73039ecb5a8df300797f27b7bfb1101f99). The earlier [failure](https://github.com/SmitVadodariya/rattle/actions/runs/50730125208) was a missing list-notation import; no expected values or rejection requirements changed. Both on a standard free runner. Pinned upstream compiler/logic source: `3237c1496bb7566637d2bacf51c67d8c984d4e56`.

## What was checked

The input is not a C or Rust stand-in. The generator consumes the original accepted [Core declaration projection](https://github.com/SmitVadodariya/rattle/actions/runs/50610167953/artifacts/17358819110) and [typed actual calling instantiation](https://github.com/SmitVadodariya/rattle/actions/runs/50615517825/artifacts/17361667165), checks both archive and inner hashes, resolves the K4 type/instantiation checks, and translates the named type declarations to their formal syntax using the original item IDs, generic terms, variant fields and default repr. The program contains only the needed declarations, not all of Core. Numeric expectations occur in the assertions, not in the layout algorithm. All geometry was reduced by upstream [`layout_of` and `shape_of`](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/logic/semantics/language/src/Layout.antt), using upstream [target-dependent generic type instantiation](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/logic/semantics/language/src/Types.antt). The positive test ran `antt check` on a cold proof cache; normal nat/char/string native extensions enabled. It admitted **42 declarations, 0 rejected, 0 holes**; 26 of those declarations are explicit numerical equalities. This is not a separate dual-kernel replay.

| Original instantiated type | Explicit WASM32 geometry | Upstream x86-64 target |
|---|---:|---:|
| Slot<u32>, size/alignment/inner offset | 4/4/0 | 4/4/0 |
| [Slot<u32>;7], size/alignment | 28/4 | 28/4 |
| Window<u32,7>, size/alignment | 36/4 | 48/8 |
| Window start/end/items offsets | 0, 4, 8 | 0, 8, 16 |
| IntoIter<u32,7>, size/alignment/Window offset | 36/4/0 | 48/8/0 |

The 32-bit target has four-byte pointers/alignment, little endian and a 16-byte integer-alignment ceiling. It is an explicit experimental target record, not a claim that Rattle already ships this backend. The x64 values independently agree with J1's executable layout query. The false version changes just the 32-bit end-offset expected value from 4 to 8. The checker rejected **that exact assertion** after normalizing it to `Path ℕ 4 8` versus `Path ℕ 4 4`.

**Measured positive checker wall time: 3.89 s; maximum resident memory 130,288 KiB (about 127 MiB).** This is just this bounded check, not the full compiler proof or tool compilation. The checker compiled separately. Both source and output receipts are retained below. The downloaded artifact was independently rehashed: 5,484 bytes, SHA-256 `cd77b2a8392a3d5cd9464c0516a0946cce22f6ec5bf1a29e22b7b02aa5668204`. The regenerated/negative declaration files differ by exactly that single expected equality.

[Generated positive source](./positive.antt) · [Exact diagnostics](./checker-results.txt) · [MIR declaration generator](../emit.py) · [K4 source and physical-input result](../../k4/evidence/README.md)

## What has not been shown

No WASM module was executed by this particular test; no production default, trusted checker, ABI or upstream code was changed. The original move/cleanup/drop path and complete 040 entry are separate. The next runtime gate must bind the real generated leaf/glue and prove or verify the live-slot interval and single-consume behavior on the actual target for full, exhausted and partial iteration before connecting a non-x86 entry point.
