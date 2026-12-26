# Three-crate reference listing: 1 worker vs 2 (run 51917589959)

**Decision: reject both configurations as byte-identical replacements. The four compiler processes exited 0; zero of the four produced the accepted historical order. There is no qualifying speedup.** This is a reference-listing prefix measurement, not a full compiler run, compiler proof, generated executable, or new target result.

[Measured CI and exact job](https://github.com/SmitVadodariya/rattle/actions/runs/51917589959/job/160517018136) · [benchmark source 6bf6479](https://github.com/SmitVadodariya/rattle/tree/6bf647990386b8af0c0be7840944001445dc2759) · [historical cold receipt](https://github.com/SmitVadodariya/rattle/tree/e97681365c33f25167b6d4eea809fa8997473ce9/universal/evidence/reference-listing-51814020259/actual-three-crate-prefix).

## What was timed

| Trial | Workers | Frontend seconds | Input prep + frontend + checkpoint pack + upload, seconds | Against pinned order |
|---|---:|---:|---:|---|
| 1 | 1 | 1751.483 | 1776.591 | fail |
| 2 | 2 | 1195.385 | 1220.497 | fail |
| 3 | 2 | 1185.007 | 1210.684 | fail |
| 4 | 1 | 1826.694 | 1851.493 | fail |

The two-worker mean frontend time was 19m50s, vs 29m49s with one worker (33.5% less elapsed, descriptive only). Mean time for all four measured steps was 20m16s vs 30m14s. These are two runs per group on **one** 4-CPU runner, with a fresh process cache for each trial, not an OS cache flush. The intensive pre-assembly stage ran in 643–657s at two workers and 1161–1231s at one. The former describes a prefix only; it is not a forecast for a full proof.

## Exact acceptance failure

Independently compared each fresh path manifest to the original cold receipt, for each trial. Excluding separately identified bookkeeping/logs, 659 of 660 syntax files, 747 of 748 names files, and 2408 of 2409 pre-assembly files were byte-identical; no substantive path was missing or added. The one substantive mismatch at *every* phase, in *every* trial, was `src/Lib.antt`.

The archived historical source-only package contains the 1292-line pre-assembly `src/Lib.antt`. Its first 126 lines, first 185 lines, and all 1292 lines reproduce the original three SHA-256 records **exactly**. Each of the 12 new source lists contains exactly the same raw lines as its historical counterpart (including duplicate counts and line endings), but in a different order. No input was sorted or normalized to pass an acceptance gate. The 1-worker repeats were identical to each other at all stages but not to history: first mismatch at line 2, 1199 final positions changed. The two 2-worker results differ from each other and from history: first mismatch at line 46, then 63 or 36 final positions changed. The earliest recovered location is syntax: at line 2 the serial result declares Syntax100_access where history declares StepSyntax100_core; at line 46 both parallel results declare StepSyntax120_core where history declares Syntax119_core. This localizes the divergence to the ordering of source declarations; it does not prove which producer/scheduling decision caused it, nor that alternate orders are semantically equivalent. Do not promote either configuration or weaken the acceptance criterion.

## Reproducibility and limits

- `receipt.zip` is the unmodified original small final Actions artifact (ID 17904436366; 881439 bytes; SHA-256 `89c725746765fa6f3645afe3506af5df5d60570fcb7b09543dcd72d172ecd301`). All 71 member CRCs and path identities passed. Includes raw per-trial clocks, lists, manifests, logs, transfer timestamps, and process results.
- `summary.json` is the exact summary from that ZIP. `independent-verification.json` records the SHA-256 of every member plus the independent line-by-line comparisons; `historical-Lib.antt` is the unmodified 24995-byte historical source file, not an executable or new implementation.
- Cold receipt (run 51855372717, artifact 17876885004): 428393 bytes; all 17 CRCs passed; SHA-256 `ce41a4378cea43fbd8e83f62c91724edc7628972486f0cf2e767b84616361b9b`. The separate historical source-only checkpoint SHA-256 is `c8bee3932d4d1c927c90e50e224f17a03f06e87c6c91c717e8457e095e93233b`.
- GitHub recorded four trial checkpoint uploads (IDs 17901606710, 17901793704, 17903102872, 17904570941). These complete checkpoints were not independently transferred or byte-verified here; the saved evidence is the smaller diagnostic artifact. No rerun, full listing, assembly, target or formal proof was performed.
- Next diagnostic: trace how declarations are ordered at those earliest mismatched positions against the genuine historical list, without treating sorting or a faster nonmatching run as success.
