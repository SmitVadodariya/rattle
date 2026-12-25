# What survived the independent listing run (2026-12-25 UTC)

[Original job](https://github.com/SmitVadodariya/rattle/actions/runs/51814020259/job/160185367368) · [original artifact, sign-in required](https://github.com/SmitVadodariya/rattle/actions/runs/51814020259/artifacts/17872629590) · [exact workflow](https://github.com/SmitVadodariya/rattle/blob/f181387fffb3da44ebd3075df4070424bb8cf783/.github/workflows/universal-verified-listing-inputs.yml) · [original harness](https://github.com/SmitVadodariya/rattle/blob/f181387fffb3da44ebd3075df4070424bb8cf783/universal/tools/prepare-verified-listing.sh)

**Verdict: incomplete prerequisite. No complete reference listing, final verified-program MIR, cache chain, or compiler theorem was produced.** No published runner evidence here proves a memory failure. Do not use this as a green proof result.

| Observation | Exact result |
|---|---|
| Pinned upstream compiler | `3237c1496bb7566637d2bacf51c67d8c984d4e56` |
| Raw artifact | `verified-listing-inputs-51814020259-1.zip`, 26,331,515 bytes, SHA-256 `7e4f461968110c4f51e18db7f11852c17668647e93156459d82ae1c2efd8912a` |
| Genuine reusable contents | 60,913,328-byte x86-64 AnTT executable and three generated sources: ABI listings, CLI source hash, logic hashes. All 4/4 internal digests and all 15/15 ZIP member digests/CRCs were verified. |
| Stage 0 | Exit 0; 16:44.57 wall time; maximum RSS reported 6,732,436 KiB. |
| Independent listing | Exit 124, exactly 4:40:00 at `timeout --kill-after=30s 280m`. The job itself had a 360-minute cap. Last logged milestone: code generation had 426 pieces. This does not say how many pieces finished. |
| Incomplete work | Summary recorded 79 named crates, 2,710 intermediate MIR modules. No retained `listing.work` archive. The harness combined excessive size and special filesystem entries into one omission reason; the evidence cannot determine which. |
| Check execution | MIR step skipped; checkpoint and artifact upload succeeded. The 3,832 KiB measurement from the timed outer listing command is **not** a reliable peak of its child processes. The 11 functions reported as not compiled precede the upstream allowlist check; this is **not** evidence that the allowlist failed. |

The `original/` directory contains all 11 non-payload ZIP members, byte for byte, including logs and timing. `verify_original.py` is a nonexecuting Python 3.9+ verifier for the unmodified original ZIP; it contains the complete original member names, lengths and SHA-256 digests. An independent raw copy was retained outside this repository artifact's retention window. Run:

```sh
python3 verify_original.py /path/to/verified-listing-inputs-51814020259-1.zip
```

## Recovery boundary and next checks

1. First restore the four actual stage-0 files into a clean checkout of the same SHA. `preflight.py` and the separate 15-minute read-only workflow verify the archive, regenerate the listing and verified-program dependency manifests using upstream code, and capture the **source tar and arguments** that upstream `mir.sh` would pass to the missing listing executable. The tap never runs the compiler. The generated source-file digests and dependency order are useful across runners; the raw tar digest is specific to the captured owner/mtime/order. This preflight is not a rerun of listing code generation.
2. Do not restart the failed work from its crate/module counts. [listing.sh](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/recheck/listing.sh) deletes old work/cache at startup; [assemble.sh](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/assemble.sh) also removes old `Piece*` output. A resumable experiment needs a tested handoff at the actual assembler phase, not merely a longer timeout.
3. Before another expensive run, demonstrate a bounded byte-preserving checkpoint round trip on an ordinary upstream fixture: freeze all referenced source modules and imports plus target, layout, statics, step and allowlist settings; record disk sizes before dropping anything; preserve completed pieces by index only after their upstream option/shape checks; reject missing, partial, mismatched or duplicate members. Compare reconstructed bytes to uninterrupted upstream assembly and retain the final upstream allowlist, target and proof checks. A checkpoint should abort as incomplete if the free space/transfer budget is exceeded. No such real full-program handoff was recovered from this run.
4. The full theorem is a separate operation: final reference listing, exact MIR, declared input graph/caches and a suitable checker host remain prerequisites. See [resource plan](https://github.com/SmitVadodariya/rattle/blob/97c72a206e5f440ecfc919759101173302984773/universal/FORMAL-CHECKER-RESOURCE-PLAN-20261226.md) and [measurement recipe](https://github.com/SmitVadodariya/rattle/blob/45ed72946ab02fb4957a691fffd086a8079c22a2/universal/tools/formal_resource_probe.py). No paid runner, claim weakening, upstream change, or theorem promotion.

The machine-readable verdict from verifying the retained raw artifact is `archive-readback.json`. This is evidence about exact bytes and the failed run, not a result from the new preflight.
