# K45 verified standalone scalar multi-function Wasm and recovery checkpoint

[Candidate 7cac20cedf0a06cafd113e418692157ac09a509c](https://github.com/SmitVadodariya/rattle/commit/7cac20cedf0a06cafd113e418692157ac09a509c), [run 51838226003](https://github.com/SmitVadodariya/rattle/actions/runs/51838226003); x64 160262676997, ARM64 160262676694 and compare 160262743390 all succeeded. Each module is newly emitted from the four original K44 official typed packets, not a linked prebuilt base. The exact exported scalar helper has ordered u8, u16 arguments and u16 result, sealed callee ID 12657741053890004266. Ordinary and traced original drivers are 637 and 940 bytes, with no imports. Exact real upstream native executable and interpreter returns 33/4/5 were preserved by K44; fresh native executable on x64 and both actual Wasm hosts agree. Observed main-call traces contain respectively 4,610 / 2 / 4,609 complete argument/result triples, against independent source-domain enumeration (these were not captured from native/interpreter). An external guarded helper was exhaustively executed in both ordinary and traced modules on all 65,536 basic input pairs; 1,280 further high/boundary pairs succeeded and 512 overflow cases trapped. Six invalid i32-representable ABI inputs trap, and six malformed typed-body/call mutations refuse. Prior K41/K43 ten original plain+instrumented Wasm files re-emitted byte-identically.

| Exact original ZIP | Artifact ID | Bytes | SHA-256 |
|---|---:|---:|---|
| [aarch64.zip](aarch64.zip) | 17869235992 | 70,526 | 2ae4d35178e991f07752fee720d367618d80449acb6bb4e347cb7aee17745abd |
| [x86_64.zip](x86_64.zip) | 17868866411 | 110,921 | 8e3d6511c9adee877475325279efbf1ccfbf61b513f106e29031f3ddb683f081 |

All 62 ZIP members and 60 manifest entries independently validated; 26 host-independent files byte-identical across both actual hosted processor architectures and local. All six extra x64 native files exactly match the local native reexecution. SHA-256 key artifacts:
- exact plain Wasm 58aa289c104a5196cc8f84e741fa6c6a819a948401c8e5e65ca06f75f57e0ea1
- exact traced Wasm 5dc2feb250514fda0e37236f64ee23dc48180eb02b161315b2d13f3180f5a91b
- full helper-domain output 61578170499dbbf651908292bde45bf5273a5f7f61f70bf5d65c8f4c57372102
- high value/overflow observations 4bf0052d17ec94318ac62fd485b0a150d92378fff9d2328b1919bafbf72dd06a
- full exact trace 0c7986ecf8334f38dfe02b8973e3e81fe99aed6dfcdddd64f789cd2e359e3f31.

`helper-domain.u16le` includes **every actual result** for the ordered grid a outer 0..255, b inner 0..255, little-endian u16, 131,072 bytes. `helper-high.json` preserves every high-value input and result or trap. `*.trace.u16le` stores the actual call arguments and result in u16le triples; exact trace 27,660 bytes. Both archive manifests cover inputs and outputs. The [native/typed K44 receipt](../../k44/evidence/native.zip) independently preserves all upstream source, interface, MIR, compile and native/interpreter logs, 96 members and 94 manifest checks.

Resume: `python3 universal/research/k45/build.py evidence45`; `timeout 30s node universal/research/k45/check.cjs evidence45`. New independent milestone: obtain upstream-native/interpreter and official typed receipts for signed i8/i16 scalar arithmetic, signed comparison and narrowing/widening, then add exact signed-width Wasm semantics and exhaustive finite diagnostics with boundary traps. Alternatively first establish a separate multi-helper acyclic call graph to widen call admission. Do not treat these as already complete. No arbitrary target ABI or full compiler theorem, real physical native non-x86 code generation, recursive calls, general memory/ownership support, or full self-hosting claimed. Main and upstream untouched.
