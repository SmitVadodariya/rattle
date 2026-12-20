# Rattle fixed-point bootstrap receipt (x86-64 Linux)

Source: `3237c1496bb7566637d2bacf51c67d8c984d4e56`. Profile: the unmodified upstream O3 profile, Git blob `33d19492cf94c11a4199ea39f040b4af940b62f2`. Execution workflow revision: [27e7a629](https://github.com/SmitVadodariya/rattle/commit/27e7a629afb59a87d4d81f37aef1a29c591b58d6). No main or upstream changes.

## Measured result

| Gate | Observed result |
| --- | --- |
| [Stage 4 optimizer/link](https://github.com/SmitVadodariya/rattle/actions/runs/50600474425/job/156134720853) | 209 optimized objects and one x86-64 compiler; isolated native alias/unit exit 7/0. |
| [Stage 5 core](https://github.com/SmitVadodariya/rattle/actions/runs/50602116481/job/156139257976) | The Stage 4 binary regenerated the core bodies, interface, codegen interface, and O3 object; all four byte comparisons passed. |
| [Stage 5 remaining front end](https://github.com/SmitVadodariya/rattle/actions/runs/50602251255/job/156140227145) | All 208 remaining crates generated across three dependency-ordered checkpoints. 627/627 body and interface products (116,473,221 bytes) matched Stage 4. |
| [Stage 5 optimizer matrix](https://github.com/SmitVadodariya/rattle/actions/runs/50602554108) | 20 disjoint O3 partitions and the downstream link job passed. |
| [Final comparison and behavior](https://github.com/SmitVadodariya/rattle/actions/runs/50602554108/job/156141044476) | A recursive byte comparison of the two reconstructed upstream-product directories passed: 627 front-end products, 209 O3 objects, and the final compiler = **837/837**. The no-argument CLI exited 1 with the usage message. Real isolated native alias and unit fixtures exited 7 and 0; neither printed to stdout or stderr. |

Both compiler ELF files (111,869,920 bytes) have SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`. The shared reference runtime image has SHA-256 `9980da911864f150123f594c692a61f4950289f77c9c538c1fda1681ffd30e01`.

The accepted Stage 4 compiler linked freshly generated Stage 5 objects to produce the Stage 5 compiler; the Stage 4 reference objects were restored separately for comparison. The equality manifest is [retained in Git](evidence/stage5-fixed-point-tree.sha256), SHA-256 `95ba42e859cc4e83a1ec6f7f1cc87af7afaa302e04b66a37747d6e8551f241f4`. This is a digest index, not a bundle of the objects.

## Recovery identifiers

| Provider artifact | Bytes | SHA-256 of ZIP |
| --- | ---: | --- |
| Stage 4 [17356070789](https://github.com/SmitVadodariya/rattle/actions/runs/50600474425/artifacts/17356070789) | 72,041,797 | `2a2e04985cff61597590f24cbd06e8996169e87b43b81a50c9d58ada544c9257` |
| Stage 5 [17356074679](https://github.com/SmitVadodariya/rattle/actions/runs/50602554108/artifacts/17356074679) | 72,076,171 | `296aadda92b9371d75bcb51f642f4d8d1b000f59680c35b117fb8852aeb4c497` |

The Actions binary artifacts expire; this source receipt and checksum index persist in Git. Independently downloaded final artifacts were checked against both outer digests and compared streaming: actual compiler bytes, runtime bytes, the complete 209-object link manifest, and native fixture result TSV were identical. Because the ZIPs have different filenames and receipts, their outer hashes are not expected to match.

**Boundary:** this is a reproducible pinned Linux x86-64 bootstrap, not a general compiler-correctness theorem. The full upstream regression/proof suites, native ARM/RISC-V/WASM compiler-target validation, hardware coverage, and Windows host compatibility are not established by this run.
