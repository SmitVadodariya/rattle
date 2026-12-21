# scalar040 native Linux AArch64 execution

[Native Linux job 156936683472](https://github.com/SmitVadodariya/rattle/actions/runs/50847844688/job/156936683472) built and directly ran both standalone little-endian AArch64 ELFs on a GitHub-hosted ubuntu-24.04-arm runner (Linux 7.0.0-1020-azure, GCC 13.3.0). This is native ARM64 execution in a hosted runner, not physical bare-metal attestation. No Wasm engine, QEMU, external callbacks, dynamic loader, or libc was used. [Tested port revision](https://github.com/SmitVadodariya/rattle/tree/6c8db0f83f96fd782d118e5f7ccff684cb217a6c/universal/ports/arm64/scalar040).

| Compiled source | Exit, stderr | Output | Compared against |
|---|---|---|---|
| [Original seed 39](../../research/k19/evidence/original-main.rt) | 0, empty | 65,585 lines / 704,099 bytes | Earlier native x64 output and independent arithmetic model |
| [Seed-only change to 40](../../research/k19/evidence/mutant-main.rt) | 0, empty | 65,585 lines / 704,159 bytes | Separately compiled native x64 mutant and independent arithmetic model |

The first 49 edge-pair outputs were identical; every one of the next 65,536 outputs changed. Eight iterator constructions, 64 calls to next, 8 drops and 65,585 scalar calls were checked inside each command. The internal compiler geometry assertions relate only to the private carriers in this entry. The genuinely source-derived numeric loop, formatting and printing go all the way to write/exit on native Linux ARM64. The experiment's instruction selection uses three narrow pinned upstream-derived integer assembly streams; it does not execute foreign ELF code or establish a generic proof of cross-ABI lowering.

**Archival readback.** The [unaltered Actions ZIP](arm64-scalar040-receipt.zip) is stored here so expiry of [artifact 17456953109](https://github.com/SmitVadodariya/rattle/actions/runs/50847844688/artifacts/17456953109) does not lose the evidence. It contains both ELFs, both raw stdout streams, compiler and source-check metadata and the runner identity. The downloaded ZIP was rehashed independently, both ELF headers verified as AArch64 static ET_EXEC, both stdout hashes checked against the pinned x64 measurements, and each complete output compared with a separate Python integer model of the original source. See [manifest and outputs](readback.json) and run `python3 check.py arm64-scalar040-receipt.zip` to repeat without running binaries.

Not a general ARM64 backend, full compiler process running on ARM64, production Rattle object ABI, formal compiler correctness result, exhaustive Linux I/O/runtime test, or an upstream release.
