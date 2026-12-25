# Native AArch64: new authentic checked-subtraction sources and direct typed root call

[Native job 160259809206](https://github.com/SmitVadodariya/rattle/actions/runs/51837338422/job/160259809206), [candidate 8803c424](https://github.com/SmitVadodariya/rattle/tree/8803c4246aa215a52a371345c1ed6a1a12b79193/universal/ports/arm64/checked-subtraction). Two independently Stage-5-compiled Rattle sources from [prior typed producer](../rv64-checked-subtraction-20261226/README.md) each produced one unchanged native AArch64 ELF. Genuine typed root/callee lowered directly rather than merely testing the C harness-exposed leaf: exact root's enter, actual user-to-user direct subtraction call, comparison/branch, and return through the pinned real generic stream lifecycle.

| Actual native case | Result |
|---|---|
| `ok` dynamic arguments | 177 distinct pairs, 94 normal results, 83 SIGILL underflows |
| `under` dynamic arguments | 177 distinct pairs, 94 normal results, 83 SIGILL underflows |
| `ok` actual original typed root | Return **67**, no output, exact original compiler x64/interpreter |
| `under` actual original typed root | **SIGILL**, source location 3:5 and exact original x64 stderr, interpreter UserAbort |
| Invalid ABI arguments | 8 per ELF, all return 126 with empty streams |
| Mutated typed leaf and root | 8 leaf + 4 root distinct refusal classes, tested against both variants (16 + 8 observations) |

All 354 dynamic and two direct-root runtime records match a freshly compiled independently executed x86-64 ELF pair byte-for-byte. The earlier 294 prior native x64 dynamic records also match; 30 added directed equality/underflow-boundary pairs per source expose both sides across 8/16/32/64-bit boundaries. Every dynamic row independently checked against arbitrary-precision unsigned subtraction; generated vectors are not claimed to be separate first-party interpreter executions. Runtime syscall instructions and real original root-to-leaf and stream-enter/leave direct calls are independently checked in native disassembly.

For authentic provenance, the original producer's 48-member archive and 55-member cross archive were independently revalidated. All 18 exact source/MIR/x64/oracle packet inputs match original producer bytes; static File location occurs uniquely in a read-only segment of each original compiler x64 ELF and is referenced by its original x64 disassembly. Fresh local native x64 objdump confirms the same location. The typed scalar transport header retains original RV64-LP64D label; no RV64 target machine code linked. The checked-subtraction leaves and reason-1 reporter regenerate source bytes exactly; a new bounded root emitter uses the actual typed root, with positive runtime seam and independent exact negatives. The generic stream/write C input is explicitly inherited from the prior checked-panic archive.

Original native artifact ID 17867294773: native.zip (708,745 bytes, SHA-256 8e199fe06aa6d03c6ebd51fbfddcd4f4ae7a8ca9bea5da5db3aa52dae1f652db), 68 members/67 hashes. Fresh local x64 raw evidence: fresh-x64.zip (128,379 bytes, SHA-256 660565fe1a74d863efc616275aa0d6d292e39abf699754bd4906cb87eec203d3), 66 members/65 hashes. Independent readback:
```sh
python3 independent_readback.py native.zip fresh-x64.zip ../rv64-checked-subtraction-20261226/sub-cross.zip ../rv64-native-panic-20261225/cross-exact.zip
```
The verifier reads exact source, machine code, fresh/previous oracle rows, and actual results without executing a stored binary. No main change. This is not full ARM64 compiler, arbitrary interprocedural control flow, or complete compiler theorem. The next stage is authentic larger user-to-user compositional call graph, coordinate with independent RV64 producer to avoid duplicate source build.
