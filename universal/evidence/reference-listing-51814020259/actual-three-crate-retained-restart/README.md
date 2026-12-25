# Actual retained-source-only three-crate restart: PASS (pre-assembly)

[Run 51861652905, job 160337804284](https://github.com/SmitVadodariya/rattle/actions/runs/51861652905/job/160337804284) restored **only** the original 1,299-path source subset into a fresh WORK with empty evaluator cache, from the same pinned compiler source and exact dependency manifest/flags. The original whole WORK artifact was not downloaded to this runner. The ordinary original frontend recovered all 1,110 omitted compiler-relevant records and reached the same original pre-assembly boundary.

| Measured checkpoint or run | Raw/work bytes | Gzip bytes where produced | Elapsed seconds |
|---|---:|---:|---:|
| Original cold complete core/os/access + fixture | 436,136,696 | 37,448,844 | 817.03 |
| Smaller initial retained subset | 172,639,518 | 15,843,113 | — |
| Whole-WORK recovery of one omitted MIR pair | 436,136,695 | — | 130.81 |
| Retained-only restart, fresh cache | 436,136,073 | — | 1,165.71 |

Retaining only source and the specified root files saved **60.42% raw bytes / 57.69% gzip bytes** at rest. It did **not** reduce the final work footprint or establish acceleration; on these observed runners it took 42.68% longer than cold start and 8.91 times as long as the one-pair whole-WORK recovery. These are individual observed times, not controlled performance estimates. The two recovery experiments deliberately have different omission workloads. Retaining raw intermediate results is therefore valuable when fast recovery is the objective.

## Independent comparison

The recovered receipt's exact initial retained manifest equals the original source-subset manifest byte-for-byte. The original and recovered manifests were independently parsed against the pinned prior comparator: all **2,409/2,409 semantic paths** match in membership, type, mode, size and SHA-256; all 1,110 previously omitted semantic records were restored. Original total 3,056 paths; resumed 3,054. The only differences across the complete manifests were two absent logs (`Ends.log`, `Main.log`) and four modified logs (`BuiltIn.log`, `Mir18152.log`, `Syntax100_access.log`, `Syntax100_core.log`); no new paths. Original and resumed counts: 548 MIR modules, four named modules. These are hash comparisons of the complete actual manifests; not a claim all transient files have identical bytes.

Exit 0, no bounded stop, final cache 524,404,341 bytes, observed work below 768 MiB, cache below 4 GiB, 8 GiB disk reserve maintained. Original source `3237c1496bb7566637d2bacf51c67d8c984d4e56`, harness `4afb76e244f1c2ebef442e63525fb4aebedf665d`. Actual original retained input [artifact 17875539330](https://github.com/SmitVadodariya/rattle/actions/runs/51855372717/artifacts/17875539330), 15,809,786 B ZIP SHA-256 `c8bee3932d4d1c927c90e50e224f17a03f06e87c6c91c717e8457e095e93233b`. Original complete metadata [three-crate evidence](../actual-three-crate-prefix/README.md); prior [whole-work recovery](../actual-three-crate-recovery/README.md).

## Receipt

[Unmodified restart receipt](original-retained-restart-receipt.zip), [CI artifact 17879026862](https://github.com/SmitVadodariya/rattle/actions/runs/51861652905/artifacts/17879026862), 203,523 bytes, SHA-256 `81e4180fb2bc4a440e68e21a16d84eda365e48b6ee7c559e1cb83a050dfceb6a`; ten ZIP members CRC clean. Contains the original initial/resumed manifests, exact comparator, boundary count, inputs, resource samples, log, observation script, termination and step outcomes. Independently checked against prior archived metadata. Raw ZIP is preserved alongside `inputs.json`, `retained-restart-comparison.json`, `resumed-boundary.json`, `termination.json` and `workflow-outcomes.json`.

## Next bounded prerequisite (not run here)

The next distinct missing witness, if resources permit, is an actual **pre-MIR / completed-names** checkpoint on the same exact three-crate+fixture manifest, captured before the first MIR evaluation in one job, restored on another, and compared against the archived 2,409 final semantic records. This tests ordinary interrupted-stage continuation instead of removing files from an already complete stage. Preserve whole actual checkpoint bytes and manifests, with the same resource limits and failure receipts; report unavailable or oversized snapshots honestly. If successful, separately measure the next genuine dependency prefix (fourth crate `global`, depending only on `core`, from the verified 79-crate closure) on its own immutable manifest. The existing three-crate checkpoint must not be reused with an altered crate manifest, since numbering, dependencies and generated source may differ.

Not assembly, codegen, target execution, full-listing resource proof, or full compiler theorem. No linear extrapolation establishes the full 79-crate footprint.
