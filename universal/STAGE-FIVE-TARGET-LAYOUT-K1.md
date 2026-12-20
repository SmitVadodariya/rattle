# Stage 5 K1: explicit experimental layout context and cache boundary

Green [K1 job 156177932503](https://github.com/SmitVadodariya/rattle/actions/runs/50614444258/job/156177932503)
on `e42d79255c7deb788d792322b462a6e49b3681f6`.
J1's existing x64 layout engine remains untouched: there is no code change
in `antt`, `rattle`, or `x86-model` relative to pinned upstream
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. Native Stage 5 accepted ELF and
exactly 837-file fixed-point inventory are checked against the original
artifact; this gate did not rebuild the native compiler or change any
default Rattle target.

## Contract

`universal/tools/target_layout_context.py` is a separate intake adapter for
experiments, not a replacement for the compiler's proof-coupled native layout
engine. With no target specified, it verifies and byte-replays the exact eight
J1 x64 rows, including subsidiary field and tag records. `wasm32-private` must
be selected explicitly. It admits **only** `usize`, pointer-size/alignment
geometry for `NonNull` (not non-null validity or lifetime), and `[u32;7]`.
It requires little-endian normalized scalar/array layout and checks each
fixed stride/alignment/extent. No actual array indexing or memory operation,
iterator/aggregate ABI, ownership semantics, or host integration is admitted.

A real independent Clang 18.1.3 program ran as x64 and as WASM32 in Node.
The WASM module's six functions were decoded as constant-only exports; the
independent probe is not a compiled Rattle target backend.

| Geometry, size / alignment in bytes | x86-64 | WASM32 |
| --- | --- | --- |
| usize | 8 / 8 | 4 / 4 |
| pointer geometry | 8 / 8 | 4 / 4 |
| [u32;7] | 28 / 4 | 28 / 4 |

The namespace binds target, explicit widths/alignments/endianness, exact source
layout witness hash, and scope version. Same-name queries produce independent
target cache entries. This experiment checks cache data against computed or
sealed layout, never accepting it as independent authority. Tests covered 11
cache entries, both directions of cross-target row replacement, one forged
same-target row, five unsupported named types, unknown target, a changed
source witness, and x64 replay requested under the wrong target.

Next material dependency: real compiler-generated concrete bounded array
index/projection with original bounds path and layout effects. The K1
geometry is an input to that gate; it is not evidence for zero-cost generic
array access, iterator drop, or the original full 040 executable.

## Sealed evidence

- Native ELF SHA-256
  `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`;
  fixed-point inventory `95ba42e859cc4e83a1ec6f7f1cc87af7afaa302e04b66a37747d6e8551f241f4`.
- Exact byte replay agrees with genuine J1 native geometry
  `45eae0699f09958c82528aa9d088e83f219d8804757e8e0c1206b8ffae3d3203`.
- Actual independently compiled WASM32 geometry receipt module
  `9795fafca67adcf8df30cc7f9e018cb57ae3af5ca294f2732391bb9a7aee800b`.
- [Actions artifact 17361506633](https://github.com/SmitVadodariya/rattle/actions/runs/50614444258/artifacts/17361506633),
  46,425 B, ZIP SHA-256
  `d71a7b719b3de9cd9afca5234ee6c7889179fd192834d88dd82603a6cde2b0e7`.
  Independent readback of the exact archive verified geometry, product inventory,
  all namespace results, and a second execution of its actual WASM module.
  No binaries or private archive links committed.
