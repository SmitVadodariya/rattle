# RV64 evidence retained in the original Rattle fork

| Gate | What the raw evidence verifies |
|---|---|
| [K19 source-owned 040](k19/README.md) | Fixture-specific standalone native RV64 program, iterator, std formatting and stdout; unchanged and changed-seed output. Does not cover the separate runtime/relocation needed in the Rust-dialect width witness. |
| [Typed v1 Operations](v1/README.md) | Real non-040 byte storage alias computation; physical original 7 and source mutation 221. |
| [Typed v2 Padded](v2/README.md) | Real cross-crate five-byte C record and native dispatch; physical source/mutant 0/1 and bounds/region negatives. |
| [Typed v3 Frugal and Levels](v3/README.md) | Closed direct copy calls, actual transitive calls and native ABI probe; physical source/mutation 42/40, Levels 7. |
| [Typed v4 total](v4-total/README.md) | Actual nine mixed-width integer scalars, an exact 64-bit stack argument, hardware 73/91, observing-callee parity and wrong-stack trap. |
| [Original runtime width, normal paths on TH1520](width-runtime/README.md) | Exact runtime-instrumented source normal paths 73/91, actual stdout lifecycle and physical observers; independently observed reachable panic explicitly refuses RV64 admission. |
| [Distinct v4 runtime original](v4-original/README.md) | Native x86-64 and official MIR both pass, but stdout lifecycle and source-location panic relocation are not ported. |
| [Integrated original-fork build](integration/README.md) | Exact experimental Rattle commit checked by the authorized isolated build and hardware workflow. |

The [source index](source-index.json) identifies original Git blobs for imported typed v1 through v3 evidence. Raw source, MIR, packets, tool witnesses, native receipts, ELF information and encoded binaries are included; external primary artifact references are retained for original provenance. None establishes a generally correct backend or a native Rattle compiler.
