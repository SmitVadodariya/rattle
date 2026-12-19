# Rattle Universal research archive

Inventory against upstream baseline 3237c1496bb7566637d2bacf51c67d8c984d4e56. Independent research branch only; Thor's baseline and stage-one branches remain separate.

## Committed inventory
- [.github/workflows/independent-abi.yml](../.github/workflows/independent-abi.yml)
- [universal/evidence/ci-50456067459.txt](../universal/evidence/ci-50456067459.txt)
- [universal/research/002-assurance.md](../universal/research/002-assurance.md)
- [universal/research/003-wasm-smoke.cjs](../universal/research/003-wasm-smoke.cjs)
- [universal/research/004-wasm.cjs](../universal/research/004-wasm.cjs)
- [universal/research/005-wasm-memory.cjs](../universal/research/005-wasm-memory.cjs)
- [universal/research/006-wasm-store.cjs](../universal/research/006-wasm-store.cjs)
- [universal/research/007-wasm-control.cjs](../universal/research/007-wasm-control.cjs)
- [universal/research/008-wasm-i64.cjs](../universal/research/008-wasm-i64.cjs)
- [universal/research/009-wasm-differential.cjs](../universal/research/009-wasm-differential.cjs)
- [universal/research/010-wasm-mutation.cjs](../universal/research/010-wasm-mutation.cjs)
- [universal/research/011-wasm-survivors.cjs](../universal/research/011-wasm-survivors.cjs)
- [universal/research/012-wasm-calls.cjs](../universal/research/012-wasm-calls.cjs)
- [universal/research/013-rv64m-wasm.cjs](../universal/research/013-rv64m-wasm.cjs)
- [universal/research/014-rv64i.cjs](../universal/research/014-rv64i.cjs)
- [universal/research/015-arm64-cross.cjs](../universal/research/015-arm64-cross.cjs)
- [universal/research/016-arm64-loop.cjs](../universal/research/016-arm64-loop.cjs)
- [universal/research/017-cross-loop.cjs](../universal/research/017-cross-loop.cjs)
- [universal/research/017-cross-loop.md](../universal/research/017-cross-loop.md)
- [universal/research/018-abi.cjs](../universal/research/018-abi.cjs)
- [universal/research/019-emulate.py](../universal/research/019-emulate.py)
- [universal/research/020-extrema.cjs](../universal/research/020-extrema.cjs)
- [universal/research/021-provenance.cjs](../universal/research/021-provenance.cjs)
- [universal/research/022-simd.cjs](../universal/research/022-simd.cjs)
- [universal/research/023-review.md](../universal/research/023-review.md)
- [universal/research/024-loop.py](../universal/research/024-loop.py)
- [universal/research/025-rounding.py](../universal/research/025-rounding.py)
- [universal/research/026-evidence.md](../universal/research/026-evidence.md)

## Reproduction
Run from repository root with Node and Python 3. On Linux install qemu-user and binutils-aarch64-linux-gnu and binutils-riscv64-linux-gnu. See the independent-abi workflow for exact commands. Generated ELF/WASM fixtures are reconstructed by scripts; historical binary bytes are not all archived.

## Preservation contract
For every experiment commit source, deterministic input generator or input files, expected results, actual output, tool versions, tested commit, exit status, limitations, and SHA-256 for retained binaries. Preserve failures and counterexamples. Store small sanitized logs under universal/evidence; use versioned release assets for large binaries with checksums and source commit. Never publish secrets or private data. Keep formal theorem statements, proof source and independent checker verdicts distinct from tests. Do not label a fixture as a compiler proof. Archive CI output before retention expiry; this is a policy, not yet an automated archival service.

## Outstanding
Historical logs and transient binaries not comprehensively recovered; full bootstrap, dual-kernel recheck, concurrency, vector extensions and machine-checked backend refinement remain open. No claim of full archive completeness.
