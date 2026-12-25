# Native AArch64: original mixed-width nine-argument call and checked overflow
[Native job 160244441124](https://github.com/SmitVadodariya/rattle/actions/runs/51832534276/job/160244441124) on Ubuntu hosted ARM64 Linux, tested source [6a747c34](https://github.com/SmitVadodariya/rattle/tree/6a747c3443ea32de8e5ac8e5d55bdfa556b47e74/universal/ports/arm64/checked-panic).

| Real native ELF | Exact return | Output |
|---|---|---|
| Original, ordinary and lifecycle observer | 73 | Empty streams |
| Genuine seed-mutated case, ordinary and observer | 91 | Empty streams |
| Genuine checked-add overflow, ordinary and observer | SIGILL (-4) | 79 exact original x64 stderr bytes (source 10:5) |
| Genuine relocated overflow, ordinary and observer | SIGILL (-4) | 80 exact original x64 stderr bytes (source 21:5) |
| Deliberately changed ninth argument | SIGTRAP (-5) | Empty streams: distinguish admission refusal from actual source panic |
| Close native report fd; direct report to /dev/full | SIGILL (-4) each | Original abort path survived two real report error conditions |

Original source and typed packets are from the pinned [RV64 producer archive](https://github.com/SmitVadodariya/rattle/tree/c8a6b7340ef854a721232bb3003eef0075fad9dc/universal/evidence/rv64-native-panic-20261225), with the source's actual independent x64 and interpreter receipts. Recreated all 9 bounded C bodies from genuine typed input, matching independently archived code bytes; 2 prior generic C stream/writer dependencies were preserved unchanged. All 55 selected original source, MIR, function inventory, and x64 receipt files match the originating archive byte-for-byte. No RV64 machine code linked. Four additional invalid typed packet forms were refused.

Actual native disassembly: caller stores ninth 64-bit argument into [sp]; normal leaf reads [sp], panic leaf saves 16 bytes and reads [sp,#16]. The native no-CRT AArch64 adapter uses real Linux pwritev2 syscall 287 to fd2, write syscall 64 for stdout, and an actual undefined instruction for the source abort. Independent native ABI check observed pointer and size_t 8 bytes; iovec fields offset 0/8, size 16 bytes; scalar widths 1/4/8. The wrong-ninth argument only changes a literal, without changing expected source panic semantics.

Raw [Actions artifact 17866791717](https://github.com/SmitVadodariya/rattle/actions/runs/51832534276/artifacts/17866791717) preserved as native.zip (757,133 bytes, SHA-256 d66ae5aca8d8ae85152a720397cf1b7730c4895033dfd1f5ae3cd065a6f7b083). All 130 original ZIP members and 129 member hashes checked. Independently verify the committed bytes without executing archived ELFs:
```sh
python3 independent_readback.py native.zip ../rv64-native-panic-20261225/cross-exact.zip
```

**Boundary:** bounded native AArch64 mixed-width checked-call, lifecycle and panic/syscall behavior. The typed source packet's original RV64-LP64D transport label remains unchanged; this is not an independent complete AArch64 typed compiler backend or the full compiler theorem. The panic C specialization is restricted to the authenticated checked-add, File/At location and abort paths. No emulator execution, no paid runner and no main promotion.
