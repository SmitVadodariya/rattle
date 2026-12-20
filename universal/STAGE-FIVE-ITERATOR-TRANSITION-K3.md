# Stage 5 K3: actual original iterator transition, native specialization and target boundary

## What executed

[Accepted K3 job 156181302359](https://github.com/SmitVadodariya/rattle/actions/runs/50615517825/job/156181302359)
on `0d9988b721b4b9a910d96c00659a49ae8e340911` used the exact Stage 5 compiler
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0` and its
sealed Core object and body inputs. The genuine 3-statement typed wrapper
borrows `IntoIter<u32,7>`, calls original Core `Iterator::next` item
**3101176498261701519** with `[Known(0), Known(2)]`, and returns its actual Core
`Option<u32>` (item 17723169604853152851). The caller creates the actual array
iterator, advances it through every possible prior consumption count 0..7,
then calls the wrapper twice and inspects the next state in the same owner.

The unmodified fixture ran in baseline x64, specializing dev x64, and official
MIR interpreter. Each matched the independent oracle on **1,536** observations,
**16,279** bytes, with no stderr. The exhausted case calls it repeatedly and
returns None each time. This does not observe side effects for a nontrivial
element destructor: u32 is the only admitted reference element.

The initial failed inspections are retained in Actions:
[50615266506](https://github.com/SmitVadodariya/rattle/actions/runs/50615266506)
pointed readelf at the internal Rattle object transport, not linked ELF.
[50615396621](https://github.com/SmitVadodariya/rattle/actions/runs/50615396621)
corrected that, then hit the existing sandbox boundary when specialization
bodies were left outside its normal mount. The accepted retry placed the
same sealed bodies inside the workspace. The fixture, proof gates and
sandbox were not weakened.

## Exact observed machine evidence, x86-64 only

- Baseline `transitionfixture::transition` makes two actual calls, including
  `_table_0` for the native specialization descriptor and the exact Core
  `next` symbol. Generic Core `next` calls `Slot::take_whole`; it uses
  actual metadata-driven strides/tag routines. This is not a separate index
  procedure presented as the iterator.
- The direct dev-linked native wrapper inlines the transition and has zero
  calls. It reads the 8-byte start at +0, rejects start>=7 or start==end
  (end +8), stores start+1 at +0, then reads one u32 slot at
  `native_base + 16 + 4*index`. None returns native zero; Some is packed with
  tag 1 and the payload shifted by 32. Those are native machine offsets and
  native register return encoding, not WASM32 layout/ABI promises.
- The actual specialized success path does not clear or zero slot bytes.
  Core's [Slot::take_whole](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/core/src/slot.rt#L88-L105)
  requires logically Full, returns the owned previous value, and establishes
  logically Empty. The Window invariant is that the remaining positions are
  Full on `start..end`. A live slot is a typed ownership fact, not a test of
  stored bits, and it cannot be inferred from x64 disassembly alone.

## Why the requested read-only target-neutral observer stops here

Pinned [dev generator configuration](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/build/src/config.rt#L55-L90)
states that it compiles each function as the specializer finishes it. This
job uses that path, not merely the separate O3 pass:

1. [quick::executable](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/build/src/quick.rt#L16-L53)
   calls the x86-64 [specializing crate](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/build/specializing/src/lib.rt#L4-L12).
   [Session::new](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/passes/quick-specialize/src/session.rt#L161-L179)
   explicitly requires the program's proof target to be x86_64.
2. [Worker::compile_directly](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/build/specializing/src/worker.rt#L86-L134)
   gets `Written::summary()` and immediately emits target object bytes with
   `backend.compile_code(written)`. The summary is header, terms and call
   names, not a post-specialization function body. The existing
   [Written methods](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/passes/quick-specialize/src/session/written.rt#L66-L166)
   expose already-native Layouts; `pack(&mut self)` is the alternate path,
   seals the session, and is not an observational read on direct codegen.
3. The O3 `Optimized` MIR is internal, not a substitute for the observed dev
   path. The [CLI object action](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/cli/rattle/src/bodies.rt#L81-L122)
   writes the native object. [verdict --mir](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/cli/rattle/src/proved.rt#L85-L95)
   writes the verdict crates, not this post-specialization native state.
   Dumping `Written::code()` here could help x64 diagnostics only. We did not
   add a misleading portable observer or alter this compiler path.

## Bounded next real gate

A finite proof/execution remains plausible but needs an earlier semantic
specialization interface with explicit target and logical ownership terms.
Before emitting a WASM iterator:

1. Demonstrate a read-only, versioned observer/serializer at the **pre-target**
   rewrite boundary that binds original item+instantiation, admitted
   concrete terms, dataflow, typed memory effects and proof context. Keep
   any x64-specific snapshot separate and its target/call policy checked.
   Do not add writes to the existing direct specialization thread.
2. Establish actual WASM32 data-layout results for `Slot<u32>`,
   `[Slot<u32>;7]`, `Window<u32,7>` and `IntoIter<u32,7>` from an explicit
   target-scoped layout authority and cross-check them without equating
   structural field numbers to byte offsets. K1 deliberately rejects those
   named layouts. K2's concrete fully initialized `[u32;7]` and J1's
   private Option carrier are necessary prior witnesses, not replacements.
3. Prove the live-window invariant and the exact move-before-drop transition:
   preserve early rejection, address alignment and bound, one consumption of
   a Full slot, no access afterward, typed Some/None return, and actual
   `needs_drop` and Window glue under the concrete instantiation. Repeat
   empty/exhaustion and partially consumed cleanup checks in the real target.
   Do not zero backing bytes, pretend all branches need no cleanup, or add a
   host counter. Until these exist, no WASM iterator emitter or full 040
   claim is authorized.

## Exact receipts

| Evidence | SHA-256 |
| --- | --- |
| Actual typed transition MIR | `9fb0c908b1a9412a0dbb2b0a1e3464d10871888f032d8eac382d3c64f557fd81` |
| Actual binary fixture MIR | `3490a30a4b396f7ff6982cf5a14d356f7ff1e5238f1a0618fd9ed725f1d37cfe` |
| Baseline transition machine disassembly excerpt | `abe2b4ed2e6ae49db0fb324902be1d14f37f6e61c41a868e5108b934f6488064` |
| Specialized dev transition machine disassembly excerpt | `7f2411fe03732b168947e595fc2e8db7d83ab6ae5b313b5dff171657659c10dd` |
| Exact emitted comparison result | `c1e1be274099f6b0431b12c04444da0e990ace12cbe695d5ebff5611da9e76d6` |
| [Artifact 17361667165](https://github.com/SmitVadodariya/rattle/actions/runs/50615517825/artifacts/17361667165), 698,712 B | `74ba6b8883a85dc6bc7d388a1afcbd3ebb1cfad9a44334e216e3229762aa5806` |

The exact provider archive was independently downloaded, every referenced
witness checked, both actual machine bodies inspected, and the same bytes
retained in a private archive. No binaries, private links, native default
changes or new cross-target artifact committed.
