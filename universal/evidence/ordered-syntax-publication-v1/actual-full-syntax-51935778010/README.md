# Ordered syntax publication v1: complete 63-task fixture verified

[Actions run 51935778010 / job 160574862872](https://github.com/SmitVadodariya/rattle/actions/runs/51935778010/job/160574862872) completed successfully on isolated candidate `f6b25f7d883ca1936e4a95f8eadc90565c36c93c`. Exact upstream source `3237c1496bb7566637d2bacf51c67d8c984d4e56`. The earlier [four-task actual fixture](https://github.com/SmitVadodariya/rattle/blob/6822c4f8c5d82b4552b5970cd6869c8391405d42/universal/evidence/ordered-syntax-publication-v1/actual-four-task-51932501135/README.md) passed before this run.

## Independent result

- All 63 actual ordinary syntax tasks and official per-result syntax checks passed in each of three independent runs: cold one worker, cold two workers, and two workers stopped after 31 normalizations and restored in a fresh work/cache to finish the remaining 32. Total: 189 real syntax checks. No names/MIR/assembly/target/code generation/compiler theorem was invoked.
- Each of the three exact completed archive manifests contains **660 semantic paths** (658 regular files and two directory entries). I independently compared every regular-file byte array across all three archives, and every path/size/mode/digest record. All 660 new-protocol records matched. All 659 non-index records independently matched the original historical manifest, including 469 source/input rows and 189 actual Step/raw/result products. The historical manifest was extracted directly from pinned cold ZIP `ce41a4378cea43fbd8e83f62c91724edc7628972486f0cf2e767b84616361b9b` and independently checked against `abedba2856ba2cf0a4bb0dbaffbfb6cc24ba01679164b08953f28086b1b0f296`.
- The two-worker and resumed trials actually finished Syntax100_fixture ahead of Syntax100_core, unlike the serial trial. Despite that different arrival order, the 126-declaration new index was identical across all runs and matches the earlier deterministic prototype SHA-256: `1a8f614859762d6c712c6e8a308615423d56a60692044f02bea5df09f8d4f5f1`. This demonstrates worker-arrival independence for this actual fixture.
- Historical index SHA-256: `d8a5b04b6676742f434ed6c7ee49c3469db4714f78e917721ee306193a1da497`. The old exact-byte comparator remains **false** (first different declaration line 3; 122/126 positions differ, same raw multiset). Neither the original order nor comparator was changed, and this is a newly identified publication protocol, not legacy replay.
- Six real checkpoint-metadata negative controls rejected changed file, duplicate task identity, stale plan, wrong archive, wrong index and wrong source identity. The stopped archive contained all 63 Step definitions, exactly 31 genuine normalized outputs and zero result declarations; restored completion matched all original and new-protocol gates.

## Observed performance, not a full compiler forecast

| Actual trial | Normalization command-group span | End-to-end CI trial command-group span |
|---|---:|---:|
| Cold one worker | 114.515 s | 309.063 s |
| Cold two workers | 62.369 s | 256.918 s |
| 31/32 stop and restore | 34.220 + 35.246 s | 264.600 s |

Two workers reduced measured normalization span by **45.5%** and whole trial span by **16.9%** on this one fixture/runner; no generalized compiler or proof speed claim. Per-command timing includes bounded one-second polling and process orchestration; trial boundaries also include input preparation, checking and archive packing. Resume end-to-end includes the controlled stop and independently restored remainder (98.882 + 165.718 s). Actual completed checkpoint sizes were 38,690,481 uncompressed file bytes per trial, stopped state 20,496,366 bytes. All bounded command exit records showed no cap/timeout stop. Configured limits were retained (768 MiB work, 4 GiB cache, 4 GiB normalizer process memory setting); peak RAM/cache use was not measured, so archive size is not a peak-memory measurement.

## Exact artifact preservation

The unmodified small outer receipt ZIP (625,089 bytes, 1,729 verified members) is committed as [receipt.zip](receipt.zip), SHA-256 `36ce05a4d78c6033a3862c4d3b8f2026afbbd9c4589c53b67e1ceaa295d458e4`. [Raw CI job output](job.log) and [independent verification](independent-verification.json) preserve exact archive digest/member checks, timing and negative controls.

| Complete artifact | Original Actions ID | Outer bytes | SHA-256 |
|---|---:|---:|---|
| r1 | 17907229630 | 3,902,300 | `83c01ff213889bf58ca9494c32271558ad1c20ba15f4f385cb7c7d22e7f14e08` |
| r2 | 17907952032 | 3,902,626 | `0f1784c3fd303f7a26b087511f5e2ce62248ac2946aec35f9a2c0de1113475aa` |
| checkpoint | 17907229633 | 2,473,705 | `b9155b9fdcb97b87ebd4d5c41ef956ab73deaf1a10a7bf4202b383c78548dd68` |
| r3 | 17907594366 | 3,899,845 | `361250c45bc46c3a188b985ee28099f43846ee3bb018cddd5e8373a1ee37dad0` |

Every outer archive was read and ZIP CRC checked; each completed nested tar archive contained 723 verified path/mode/byte records, stopped nested tar 596. All four complete raw input/output/checkpoint archives were independently preserved in the owner's private Library, with exact outer sizes and SHA-256 verified. This Git evidence branch intentionally stores the full receipt and independent archive manifests/digests without duplicating those four larger ZIPs in the public repository. Original Actions artifacts are temporary.

## Remaining acceptance boundary

The worker-order race is eliminated for this tested ordinary syntax fixture under the separately versioned protocol. This does not yet establish crash-consistent publication itself: the successful stopped/resumed trial stopped before result declarations. The next bounded ordinary verification should cover interruption *during* module publication, recovery from an inconsistent index/module/checkpoint state, and strict rejection of undeclared or altered entries while preserving actual module bytes. No broader phase is launched by this evidence commit. Main, the legacy reference/comparator and full compiler proof remain untouched.
