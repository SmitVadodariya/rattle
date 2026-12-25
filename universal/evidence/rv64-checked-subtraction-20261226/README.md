# Checked u64 subtraction: original Stage-5 typed MIR to a physical RV64 Linux board

## What changed

The prior dynamic [addition checkpoint](../rv64-dynamic-arithmetic-20261226/) used an existing nine-parameter function. This checkpoint introduces two new Rattle sources and an additional unsigned MIR operation, `sub_strict`. A fresh unmodified host compiler/interpreter compiled both programs. Its typed reader produced packed MIR and a separate leaf and main-body report per program. The exporter, rather than a hand-written packet, reported unsigned comparison, the checked-borrow branch, a direct call to the original panic function with reason 1 and source location, and the plain subtraction on the succeeding edge.

The original compiler's x86-64 image is also the source of the per-image 256-byte static File. It was found at precisely one offset in a read-only PT_LOAD segment and its address is referenced by the disassembled `sub_fixture::subtract`. We did **not** claim an independent typed-static export for this locator. The genuine compiler panic source maps code 1 to `attempt to subtract with overflow`. Generated code reconstructs the filename/line/column from the actual file words and packed location (3:5); it does not embed the native output transcript.

## Evidence chain

* [Typed producer](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51832567756), [source](https://github.com/SmitVadodariya/rattle-rv64-native-check/tree/43b6901b21150fdb189d5d5a8eaf9ff571a99179/rv64-sub-typed).
* [Cross-build and board](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51833072971), [implementation](https://github.com/SmitVadodariya/rattle-rv64-native-check/tree/27908ef72fd624b8b44ca1f185425ad1ac090fa4/rv64-sub-run).
* `sub-cross.zip` is the exact cross-job upload. It contains `typed.zip` (the exact producer's original 42,331 bytes), both raw input programs, packed MIR, typed text, original x86-64 images and oracle outputs, two x86-64 and two RV64 harness images, target headers and disassembly, generated C, original core source, the lowered core and syscall shell, verifier/build sources, raw host execution rows, source references, and a SHA-256 manifest.
* `sub-physical.zip` is the exact board-job upload. The same cross manifest was checked before execution; it carries raw physical per-invocation argv, return status, stdout/stderr hex, independent board identity and summaries. `readback.json` was generated on another machine after downloading both artifacts and rechecking them without executing the archived binaries.

## Observed results

Two separately compiled source variants, 147 distinct argument pairs each: all 294 board invocations matched the independently computed unsigned-difference/underflow oracle and host bytes. Each image produced 74 successful 64-bit results and 73 SIGILL outcomes with the location-bearing original failure message. Of these, the actual original source invocations are directly corroborated by native x86-64 and the original interpreter: return 67 after obtaining difference 1, or panic with a backtrace and original x86 SIGILL. Other vectors test the source-semantic expectation; they are **not** claimed as 294 original interpreter executions. Eight invalid typed variants are rejected for each source (the same eight mutations, not sixteen distinct mutation classes). See readback for exact hashes and board identity.

## Boundaries and reproduction

This is a closed lowering of a new genuine two-argument leaf, called through a C harness, not general Rust, compiler self-hosting, a fully lowered root, or a proof over all inputs. It claims a limited checked source operator, not full RV64 runtime coverage. No emulator substituted for the hardware. For future work, the sharp next boundary is lowering user-to-user function calls/composition from authentic typed MIR and eliminating the harness around that original call; do not infer support by extrapolating these counts.

Run `python3 verify.py sub-cross.zip sub-physical.zip CROSS_SHA256 PHYSICAL_SHA256` with the GitHub artifact digests in `readback.json`. The verifier checks container digests, manifest coverage, file-by-file hashes, raw-oracle bytes, machine identities, source counts, and native/host result parity; it does not require an RV64 runner. To execute the experiment again, the two pinned original workflow sources are in `sources/`. The initial producer registration attempt had an unquoted colon in a workflow name; it was a YAML error, not a compiler failure. The cited producer run is the corrected passing one. Historical jobs/previous branches remain untouched.
