# Stage 5 J1: actual original 040 layout and a rooted Core Option carrier

J1 is two distinct pieces of evidence, not an iterator port or a claim that
native Rattle's ABI becomes WASM's ABI. The existing exact Stage 5 compiler
(`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`) and
unmodified original 040 binary MIR
(`d32f93e4d611909b1d3b660e58325ad63830408896f85f34b255e75f392eca33`) are
read from the accepted check points. No main, upstream or default target changes.

## Existing compiler's x86-64 answers

[Reference CI](https://github.com/SmitVadodariya/rattle/actions/runs/50613850591/job/156176046975)
runs the actual layout engine from pinned Stage 5 objects. The inspector
creates the declaration map, instantiates original 040 main's actual type
terms, and queries `Types::layout`, `Shape::field`, `Shape::tag`, and
`Shape::variant_of_tag`. It does not hand-compute native offsets.

| Native x86-64 type | Size / alignment | Measured fields / tag |
| --- | --- | --- |
| `[u32;7]`, `[Slot<u32>;7]` | 28 / 4 B | element offsets 0, 4, 8, 12, 16, 20, 24 |
| `Slot<u32>` | 4 / 4 B | sole field at 0 |
| `IntoIter<u32,7>` | 48 / 8 B | Window field at 0 |
| `Window<u32,7>` | 48 / 8 B | start 0, end 8, slots 16 |
| `Option<u32>` | 8 / 4 B | full 4-byte tag at 0, Some payload at 4, no untagged variant |
| `usize` and `NonNull` | 8 / 8 B each | x86-64 only |

Valid tags are 0 and 1; tag values 2, 255, 256, and larger boundaries tested
did not resolve to a variant. This is important: a single-byte read would
mistake raw 256/257 for valid variants. No physical geometry from the 48-byte
iterator is applied to WASM.

## Actual closed WASM seam

The same checked-in fixture went through native x86-64, upstream MIR interpreter,
and the guarded WASM lowerer. It exercises the original Core Option item
17723169604853152851. Actual 17-statement MIR contains one rooted storage
lifetime, a conditional typed constructor/store on each arm, a local borrow,
`VariantAt`, distinct Some and None cases, a field address/load **only on Some**,
and unreachable otherwise. The target uses a chosen private two-word carrier
with no exported memory, imports, calls or ABI-visible address or usize.

[Target CI](https://github.com/SmitVadodariya/rattle/actions/runs/50614107287/job/156176848393)
decoded the actual WASM instruction stream and compared 4,265 observed
results, 45,832 bytes, against all three reference outputs. It also refused
six changed typed witnesses and a false one-byte tag geometry, and observed
actual traps for separate test-only internally invalid tags 256 and 257
before reading any payload. Those fault modules are not accepted output.

## Gated target-layout handoff

The [language target record](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/logic/semantics/language/src/Target.antt)
has pointer width and alignment, maximum integer alignment, endianness, and
target capabilities. However, the actual [layout implementation](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/abi/layout/src/lib.rt)
explicitly targets x86-64 Linux; [Concrete](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/abi/layout/src/concrete.rt)
collapses usize/isize to u64/i64 and the current proof and caches are
x86-64-indexed. A new target selector cannot be a pointer-width change alone.

Next integration gate: explicitly couple an isolated target contract, concrete
types, aggregate layout and cache namespace, first replaying exactly these
eight trusted x64 geometry records and rejecting cross-target witness reuse.
Then validate a real WASM32 word/pointer/layout definition and separate
target data layout, including checked usize and nested element projection.
Only then take real Core slots/ownership/drop composition from I1. Do not
skip glue resolution, substitute an index-only iterator, or hide unsupported
formatting/host output behind an implementation-specific shim. No general
WASM, ARM or RISC-V ABI or original 040 executable is established by J1.

## Exact witnesses

| Evidence | SHA-256 |
| --- | --- |
| x64 engine TSV | `45eae0699f09958c82528aa9d088e83f219d8804757e8e0c1206b8ffae3d3203` |
| actual fixture MIR | `34252d0bd367dbcd292d7055214cc58df8f51375878e8ce449e8d19ef621f155` |
| typed MIR | `189903912e22c966dfbe6d23234e680579da6a56f9aa7bf3df022990e249aef1` |
| result | `49c3ae700eee98566c2987b0f96ab60074fb43e20ffa114f22a39a60ce6135ed` |
| actual WASM | `f229a5f4d5a3f563a06387e915be393a26784a6ed9cf8bbbc1b6c14e3e0f2a55` |
| native provider archive 17361495775, 71,721 B | `5c58e378e5f5d5cafcb0a6993692cd94fe96d79a1e2b389cde815e58b64d79c8` |
| WASM provider archive 17360464164, 98,559 B | `7b7d6b5c73487e4e7567210375d48ae0e07063914975a9c8cf93828fa0a991af` |
| independent readback, exact private bundle, 171,693 B | `3e8de812c8a4e5a40e851ca0b9db52808709d0a7ce9b9bc25f376829b5d7e4d9` |

Both original archives were independently reread, redigested and checked for
identical MIR/reference geometry/results, both fault traps, and all seven
pre-emission rejections. No binaries or private links are stored in Git.
