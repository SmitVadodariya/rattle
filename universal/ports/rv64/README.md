# Experimental RV64 typed port

An **opt-in, fail-closed** path in this Rattle fork for the supported RISC-V Linux LP64D scalar subset. It builds the sealed **nine-argument total Rattle caller/callee** from the project's genuine packed compiler MIR and checks its mutation. It does not change the production compiler or claim an RV64-hosted compiler or formal compiler theorem.

## Verified entry point

For a cross-build, use Linux, Python 3.11+, GNU RISC-V GCC/binutils, and QEMU user mode. Get the exact [public producer ZIP 17423300584](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/50765881166/artifacts/17423300584). Its SHA-256 is **3587f194bdfbf655b937468d254bca582ebe5e237d81906af4b65c7d7fa3bad6**. The port recomputes that hash, then freezes the native x86 and official interpreter results, exporter, source, target packets and packed MIR hashes independently from the ZIP's claim.

    bash universal/ports/rv64/build.sh /path/to/producer.zip /new/output qemu-riscv64-static
    python3 universal/ports/rv64/check-runtime-boundary.py

A working QEMU prefix is only required on a non-RV64 host. With a cross/native-compatible GNU RISC-V toolchain installed on Linux riscv64, omit the third argument to execute directly. Python verifier output and an exact input hash manifest are under the requested output path. Do not treat native execution on an unverified host as new physical-machine attestation.

The durable, already checked hardware binaries need no network or toolchain to replay:

    python3 universal/ports/rv64/replay.py /new/replay/dir /usr/bin/qemu-riscv64-static

On Linux riscv64, omit the QEMU argument for direct replay.

## What ran

The [separate runtime-width gate](evidence/width-runtime/README.md) now verifies the two exact original Rust-dialect **normal paths** with real start and stop on physical RV64. The original **reachable panic path** still fails closed; the basic scalar build below intentionally keeps its broader runtime refusal.

[Verified physical execution from this fork's exact checkout](evidence/integration/README.md) · [complete carried-back evidence index](evidence/README.md).

- [Accepted total nine-argument source, mutation and physical proof](evidence/v4-total/README.md): a real direct call across separate RV64 object files. All eight argument registers and the full ninth 64-bit stack argument are observed; the callee receives the real unchanged values. Source and mutation return **73 / 91**; a wrong ninth-slot expectation traps. The original typed leaf and caller source plus native/interpreter results are in the same directory.
- [Separate runtime-instrumented original](evidence/v4-original/README.md) remains deliberately rejected by the port. Its compiler-generated file-path relocation, strict-overflow abort reporting and actual shared stdout lifecycle are not implemented. The source has not been replaced to pass. The executable scope test checks the genuine original refusal and a rejection-only negative involving the unmatched real runtime edges.
- Raw metadata records artifacts, ELF SHA, tool source digests, and the isolated board job. Hosted evidence is not a language/ABI generality proof. An experimental branch preserves all inputs for review; `main` and upstream are unchanged.
