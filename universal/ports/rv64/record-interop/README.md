# Five-byte record, GCC/Clang RV64 interoperability

This is an experimental **ordinary C ABI** gate. It does not widen the IR importer, prove memory safety, or run the Rattle compiler on RV64. The app and producer C translation units are the real separately lowered Rattle app and record constructor from [the typed-input build](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/50748105928). They are not manually rewritten in this change. Source zip: artifact 17414293979, SHA-256 `4124285626b0d050e4a0d9f3e5ddf6e1b0710f69bd1632b2d275752fcd7f913b`. Original .rt, mutation and original x86 native/interpreter terminal results are preserved in source/; both lowered app copies are byte-identical. The after-field mutation changes only the producer. Inputs are source-hashed before build.

What is new: the original check linked two GCC-lowered Rattle objects. Here a separately authored Clang caller outputs the five named bytes of a GCC-lowered Rattle return value. In reverse, Clang supplies a normal C record and the actual GCC-lowered Rattle app consumes it, mutates one field and runs its original equality checks. The normal Linux static C runtime calls main; no custom entry shim supplies the results. Separate translation units and symbol-table checks rule out cross-unit source-level inlining. Test stdout and process status, not a fixed register layout or assembly mnemonic. Do not infer an ABI for other records or non-C Rattle representations.

| Direction | Cases |
|---|---|
| Rattle → independent C reader | Original bytes 00 01 02 09 04; source mutation 00 01 02 09 05. Both must write all five bytes, return zero and have no stderr. |
| Independent C producer → Rattle | Original returns 0, private tail change returns 1, already-set second field returns 0 (the app overwrites it), private middle change returns 1. All streams empty. |
| Rattle → Rattle baseline | Original returns 0; source mutation returns 1 (native compiler and interpreter reference). Both streams empty. |

On Linux with gcc-riscv64-linux-gnu, binutils, static cross libc headers/libraries, clang, Python 3, QEMU: `python3 gate.py build stage`, then `python3 gate.py verify stage qemu.json qemu-riscv64-static`. On physical Linux RV64 run `python3 gate.py verify stage native.json` against those same binaries and compare JSON byte-for-byte. A build or QEMU pass alone is not hardware evidence.
