# Stage 5 I1: genuine original 040 iterator and cleanup boundary

[Passing I1 job 156164508006](https://github.com/SmitVadodariya/rattle/actions/runs/50610167953/job/156164508006)
on `9956ed0e130650c6f55972c27ff627444f58354b` decoded the exact
[unchanged 040 program](https://github.com/SmitVadodariya/rattle/blob/07bbbade47e6eb8d4cb93ab6f7f0884894d52ccc/universal/fixtures/scalar/src/main.rt),
its accepted binary MIR, and the Stage 5 Core MIR. No source or default target
for 040 was changed. The runner additionally built the independent
`iterfixture::take7` with the same accepted Stage 5 compiler.

## Bound and identity, not an iterator substitute

- Original 040 constructs the seven-element u32 array, forms separate by-value
  outer and inner iterators, and dispatches `Option<u32>` variant 1 to its
  payload and variant 0 to loop exit. Both iterator roots have real scoped
  storage and get the original Core cleanup call. There are 49 ordered pairs.
  The separate 65,536-iteration LCG portion uses direct scalar loop MIR and
  is not evidence for a third array iterator.
- The consumer has the same MIR subtypes: `Type(Int(U32)), Const(7), Array(0,1)`,
  `IntoIter<u32,7>` and `Option<u32>`. It makes one actual call site each
  to `IntoIterator::into_iter` **13964988360723914664**,
  `Iterator::next` **3101176498261701519**, and
  `Drop::drop for IntoIter` **8449337010140951690**. Original 040 has two
  static sites each for those exact functions.
- Native Linux x86-64 and the official MIR interpreter returned 536 exact
  prefix fold results across 67 seven-element arrays: 402 early breaks at
  counts 1–6, 67 breaks after item seven, and 67 ordinary exhaustion cases.
  The rotation/XOR oracle independently computes the algebraic weighted
  contributions rather than rerunning the iterator. All 5,747 result bytes
  matched. Interpreter returned 0 and both stderr files were empty. This
  witnesses correct observable u32 iteration and traversed cleanup paths,
  not destructor side effects for an element type with nontrivial Drop.

## Actual typed layout and required target gates

Pinned [array iterator implementation](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/core/src/array/iter.rt)
and [slot implementation](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/core/src/slot.rt)
explain, and the generated Core MIR confirms, these boundaries:

| Actual Core operation | Concrete prerequisite before a non-x86 execution claim |
| --- | --- |
| `IntoIter` 16244485790740137073 contains `Window` 1930693577956185761. Window has `Usize, Usize, [Slot<T>;N]`. `Slot` 13522817929328472137 wraps `MaybeUninit<T>`. | Obtain layout from the selected target's real type/layout facility. Keep usize alignment, array stride, ownership and storage of the two live iterators distinct. The witness's logical fields/variants are not numeric WASM offsets. |
| `into_iter` calls `slot::from_array` 12401001413336440019, whose actual MIR is a generic typed transmute, then constructs start=0, end=N and the initialized array of slots. | Prove selected concrete source and destination size/alignment and byte initialization. No blanket transmute approval; retain the compiler's actual ownership transition. |
| `next` tests index >= N or index == end; success stores strict index+1, forms a nested `Field/Field/Element(index)` address and calls `Slot::take_whole` 8072197529895318436. That body uses `SizeOf(T)`, a typed short-slot temporary, and loads at both Slot and T types. | Specialize the real verified u32-sized path only after validating the target layout; carry array bounds and aligned element proof into the emitted projection. Require 0 <= start <= end = 7; no increment or load after exhaustion and no previously consumed-slot load. Reject arbitrary projections and unsupported T. |
| `Option` 17723169604853152851 variants are `[]` and `[T]`. Actual next constructs variant 0 or 1; caller uses `VariantOf` and `Extract(1,0)`. Real Option Drop 7988871752271903412 uses `VariantAt` and a type-dependent `Method` call. | Resolve real target tag/payload representation and selected concrete Drop implementation. Preserve no payload access for None; reject wrong variant, unresolved generic dispatch, and unexpected call origin. |
| Iterator Drop stores start=end, makes a bounded slice and calls `clear` 17078354789434516078 plus generated Window Drop 17924270456139803606. Clear's MIR tests `needs_drop` 7281988228242725011 and can loop through slot clear; actual Window symbol is resolved, its complete body and specialized proof are not accepted by this gate. | Prove specialization/reachability of the u32 drop path, including generated glue; no blanket erasure of cleanup or extrapolation to nontrivial T. Check early exit, exhaustion, nested lifetime independence, and forged layout rejection before adding formatting or host ABI. |

Existing P1 fixed projections and L2 pure leaf calls cannot encode this
target-dependent memory, partially initialized aggregate, Option representation,
or cross-function borrow/cleanup graph. No WASM/ARM64/RISC-V iterator emitter
was added. The next gate is obtaining the admitted target layout, then
lowering this actual specialized Core graph with the existing native/MIR
corpus and explicit guard rejections. Only afterward should unchanged 040
try nested iteration; stdlib formatting and host output remain separate.

## Sealed evidence

| Record | SHA-256 |
| --- | --- |
| Actual Stage 5 native compiler | `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0` |
| Actual pinned Core MIR | `9aa8bf9edc0085b64f2694d035e21902879081628621d0736dbd087ccd80121f` |
| Original binary 040 MIR | `d32f93e4d611909b1d3b660e58325ad63830408896f85f34b255e75f392eca33` |
| Actual I1 probe MIR | `7adcda4077c164d5b3ffc65cf4dd38ea12f62b746b40f742e2c3cd3357d558ec` |
| Typed Core dump (10 functions, 5 declarations) | `2a11021a79c5da533b63838a9ad1573e0ce08afd96eac4ac9752ef2b4ef76533` |
| Native, interpreter and independent oracle | `162ac0c518eb74c71629a11eac0ff006fa76e33ebc251c0159e61a67c9e406ee` |
| [Actions artifact 17358819110](https://github.com/SmitVadodariya/rattle/actions/runs/50610167953/artifacts/17358819110), 288,753 B | `ab19f31077b60c53d77e850166c69d6c57d112beb645b089b4431870ec5e17dd` |

An independent full artifact readback matched the three outputs, five pinned
products, and original/probe Core identities and typed definitions. Exact
ZIP bytes were preserved privately; no compiled artifacts or private links
were committed.
