# Composite AArch64 exports (experimental)

Consumes the retained Stage 5 typed witnesses for the checked array and P1 record/loop functions. The bundle uses the existing strict admission logic, emits deterministic assembly after every member passes, and refuses duplicate exports or overwriting an existing file. It does not change the compiler driver.

On an AArch64 Linux host with GNU C and binutils, run `python3 universal/ports/arm64/composite-exports/verify.py` in a fresh checkout. Both input ZIPs remain in their original peer directories. The workflow records their digests, the actual typed inputs and ABI geometry, numeric input stream, independent expected stream, actual stdout/stderr, tool versions, exit codes and ELF. The C consumer feeds each generated function's output to the other in one linked process. This is an ABI integration check, not a Rattle-generated inter-function call, a self-hosted ARM64 compiler, or a formal proof.
