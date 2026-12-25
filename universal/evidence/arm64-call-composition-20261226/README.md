# Native AArch64: freestanding genuine three-function source composition

[Native job 160262912392](https://github.com/SmitVadodariya/rattle/actions/runs/51838301272/job/160262912392), [isolated candidate 1f578d66](https://github.com/SmitVadodariya/rattle/tree/1f578d667e9f197607ef96bf562eae4e43ec0cde/universal/ports/arm64/call-composition), [prior original compiler and RV64 source evidence](../rv64-call-composition-20261226/). Four genuine separately compiled original source roots, all 12 actual typed MIR packets and original x64 static File references verified. No C leaf harness, libc CRT or RV64 machine code in primary ELF. Source call graph has root → compose → two direct difference calls, checked borrow panic, real original stream startup/exit. AArch64-specific no-CRT entry and syscall boundary use actual Linux report and SIGILL abort.

| Original source | Native primary result | Native observer path |
|---|---|---|
| Normal | 71, empty streams | start, compose, first difference, second difference with actual first result, leave (265 bytes) |
| High-bit edge | 73, empty streams | Same five genuine events (265 bytes) |
| First nested subtraction fails | SIGILL (-4), exact original 82-byte report | Only first difference is entered, report + three events (241 bytes) |
| Second nested subtraction fails | SIGILL (-4), exact original 83-byte report | Both calls entered; second receives computed first result, report + four events (295 bytes) |

The eight ARM64 direct executions and freshly compiled freestanding x86-64 images match all original source/interpreter and archived x64 observable outcomes. The distinct failing nested source locations are bound to the actual interpreter's `composition::compose at [1]` and `[2]` call trace. Native disassembly confirms two direct difference calls, actual original root-to-compose, stream start/leave and entry-to-root, genuine checked panic/abort. Four observer images have explicit call instrumentation; primary images do not trace. Eleven changed typed packet classes were refused on all four sources (44 refusal observations). The four source programs are distinct; eight executions include separate observer images, not eight source programs.

Original [Stage-5 producer 51837126333](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51837126333) nested exact ZIP with 76 members and prior cross archive 153 members (152 hashes) verified. All 40 original source/typed/oracle input files byte-exact across prior and current archives. All 12 source function C bodies regenerate identically; prior generic core/stream/writer C source preserved explicitly. Actual source File bytes are found at unique readonly original x64 PT_LOAD addresses referenced by original disassembly; fresh local x64 objdump independently confirms same addresses and direct-call graph. The original typed transport retains RV64-LP64D wire label; this is an independently native AArch64 implementation of that closed source shape, not a complete target compiler.

- Original native Actions artifact [17869330756](https://github.com/SmitVadodariya/rattle/actions/runs/51838301272/artifacts/17869330756): native.zip, 225,683 bytes SHA-256 09cc6160aedb98031222452b786fb85bee03d13b0558d746c1fcd6728a5c10a3, 188 members and 187 manifest files.
- Fresh local x64 actual execution evidence: fresh-x64.zip, 222,778 bytes SHA-256 d20abc6b4ee9804936857069b157dd72a25bc973c8f277acdf7394c0c84b8147, 200 members/199 manifest files. An initial local receipt JSON serialization variable-name mistake was corrected *before* published candidate; the already-rebuilt x64 images were rerun and verified unchanged. No failed native job or unverified result concealed.
- Independent replay without executing archived code:
```sh
python3 independent_readback.py native.zip fresh-x64.zip ../rv64-call-composition-20261226/compose-cross.zip ../rv64-native-panic-20261225/cross-exact.zip
```

This gate improves independently verified native ARM64 source composition (two nested typed calls without a C leaf harness). It is not general compiler bootstrapping, complete operator/control flow, whole std, arbitrary dynamic root programs or a formal theorem. Earlier dynamic arithmetic and checked subtraction evidence remain on their separate branches. Main was not changed. Next source producer covers mixed-width dedicated arithmetic helpers with typed branch routing; coordinate shared producer with RV64, not a duplicate original compiler run.
