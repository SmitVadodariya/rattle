# Stage 5 P1: one real Rattle private record composed with bounded control

This is compiler-origin composition of M1 and F1 on one checked-in, unchanged
source fixture across native x86-64, official MIR interpreter and WebAssembly.
It does not compile the original full 040 entry to WASM or change any default
target. No new runtime, output shim, arbitrary pointer semantics or foreign calls.

1. [Original reference attempt](https://github.com/SmitVadodariya/rattle/actions/runs/50609618016/job/156162772801)
   correctly rejected implicitly dropping the owned Rattle record. The fixture
   was corrected by explicitly consuming that record after the final borrow,
   not by adding a destructor or bypassing the compiler's lifetime checks.
2. [Accepted source reference](https://github.com/SmitVadodariya/rattle/actions/runs/50609719283/job/156163095618),
   head `01af06104b41f2fbdaf2f35afb52323fe19884b1`, uses the pinned Stage 5
   compiler `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
   Real typed MIR has 27 statements: sole rooted direct private storage,
   one fixed-layout two-u32 record, loop with five trips and cases 0/1/default,
   in-arm field read, a post-loop field store, then the exact two non-escaping
   extracts in the same lifetime. The unused debug/source static is erased.
3. [WASM runner](https://github.com/SmitVadodariya/rattle/actions/runs/50609880167/job/156163590009)
   head `76a41a37e1131e4025e7e4e485171aa28ca780c4` verified one loop and br_table,
   four bounded aligned loads and three bounded stores in a fixed private
   page, no imports, no calls, no exported memory. Only a scalar leaves the
   function. All 4,265 data points are identical across actual WASM, native
   x86-64, upstream MIR interpreter and independent algebraic oracle:
   45,223 bytes SHA-256 `688472f4542d333c577d5221aa5d0ff272ad24a28cb4e1c8384646fe81072985`.
4. Six malformed witness controls rejected before issuing WASM: unsafe bound,
   zero induction step, duplicate branch case, incorrect exit, escaping
   pointer, invalid field. Sensitivity-only variants separately changed all
   4,265 results when shortening the loop and 4,252 when moving the post-loop
   store to the other field, matching their independent expectations.
5. Raw compiler MIR SHA-256 `f9b698c75db4e9e4ab1eb5490d7500fb747f610d0d5dc45fe5069994bdd616f4`,
   typed dump `977324cba99f5496b7b6511bd1f29daa43a1b918761c5f11e1dbbbba0a96d67a`,
   WASM module `2dc529b6b74bf38aabbf56794d4e913d3bacca077aa7030a169e0a41ce1c5bc7`.
   GitHub references artifact 17359840582 (71,553 B, ZIP SHA-256
   `ecba5ca4e7c8b610bd5bed8828f72ee52ec5d2adc766a7480eff6dcdfd72e6a8`),
   WASM artifact 17359109421 (99,347 B, ZIP SHA-256
   `84fefbc3633653c40be737a63a3474ab8bac0693eafdfe65a10b773ca64bf096`).
   Both original artifact ZIPs, equal MIR/output bytes and negative controls
   were independently downloaded and checked. Exact private archive:
   172,349 B, SHA-256 `e330aaa8010e31b3fb24eed1b4584fb248723b23798e0f2ffb5382f74bf5fce9`.
   No binaries, private archive links or private data were committed.

Original 040's measured main remains outside this admitted composition: nested
iterators/drop, transitive calls, opaque runtime/formatter lifetimes, and host
output still need actual target integration; existing native/reference proof
and L2 scalar-only cross-target proof are unchanged.
