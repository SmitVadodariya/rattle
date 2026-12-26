# Ordered syntax publication v1: four real tasks verified

[Run 51932501135 / job 160564484377](https://github.com/SmitVadodariya/rattle/actions/runs/51932501135/job/160564484377) completed successfully on the isolated candidate `af794576efe2a054243b6633e1f673aa3baf8613`. Source pin: `3237c1496bb7566637d2bacf51c67d8c984d4e56`.

## Independent readback

- Original [small receipt](/SmitVadodariya/rattle/actions/runs/51932501135/artifacts/17906366111) (111,361 bytes, SHA-256 `a18286993494c85b13d9ce55e4e01c920938d01d8f7c2da9706bea277c5bcdf4`, 85 members) is preserved byte-for-byte in [receipt.zip](receipt.zip).
- Original [real input/output/checkpoint file](/SmitVadodariya/rattle/actions/runs/51932501135/artifacts/17906167483) (4,970,062 bytes, SHA-256 `e6f88807561348f058f6ec1aee33745a11b04d84dd7ce756a97c1d6ab0e1c312`, 1532 members) was independently read and CRC-verified. A private owner Library copy of these exact bytes was preserved and checked. The GitHub Actions artifact itself is temporary; this Git branch retains the immutable small receipt, raw job log and [verification of every member](independent-verification.json).
- All three completed nested work archives had **487** paths, 3,138,465 uncompressed file bytes, and independently verified complete path/size/mode/SHA-256 manifests. The stopped checkpoint had 479 paths and 2,700,508 bytes; both normalized first tasks and all four Step definitions were present; no result declaration had been published. Actual restoration and remainder checks passed.
- For each completed run, independently matched 469 actual source/input rows and all 12 non-index real syntax products against the previously verified original syntax manifest: `Syntax100_access`, `Syntax100_core`, `Syntax100_fixture`, `Syntax100_os`. This means 36 actual Step/raw/result matches across the three trials. Four official syntax checks passed in each trial.
- The generated index and all 12 non-index raw outputs matched byte-for-byte across the cold one-worker, cold two-worker and stop/restore two-worker trials. The common new eight-declaration index SHA-256 is `45f4f5ed0c7e8f2e15b2d2da765074aafff2f0885fcba88c089691d84ef1c808`. The original accepted historical subsequence for the same tasks differs at four positions; no claim of legacy order equivalence.
- Six negative checkpoint controls refused changed-file, duplicated-task, stale-plan, wrong-archive, wrong-index and wrong-input-identity cases.

## Observed timing

| Trial | CI command-group wall time |
|---|---:|
| Cold 1 worker | 24.810 s |
| Cold 2 workers | 23.824 s |
| Stop after two normalizations + restore and finish | 29.313 s |

Timing derived from the original timestamped CI job log; includes orchestration, source validation, checkpoints and one-second polling overhead. One observation per configuration on the small fixture does not support a general speedup claim.

## Scope and next gate

This is a **new** publication protocol, not a modified historical comparator or regenerated legacy golden. The actual pinned ordinary syntax routines were exercised; the existing byte-for-byte historical comparator remains unchanged. Only 4 of 63 tasks and 8 of 126 declarations were validated. No names, MIR, assembly, target execution, code generation or full compiler theorem was run. Main remains untouched.

A separate bounded expansion to the full 63-task syntax phase is now justified: enforce the original non-index path/bytes/mode set (all 659 unchanged semantic records) and compare the new versioned 126-declaration index across one worker, two workers and stopped/restored work. Retain actual syntax outputs and negative evidence, preserve resource bounds and no legacy claim.
