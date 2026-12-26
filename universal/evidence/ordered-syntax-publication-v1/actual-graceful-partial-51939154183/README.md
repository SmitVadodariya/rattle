# Ordered syntax publication v1: graceful recovery from a real partially published state

[Actions run 51939154183 / job 160585498102](https://github.com/SmitVadodariya/rattle/actions/runs/51939154183/job/160585498102) completed successfully on isolated candidate `4b041abad6e9f850a5043591a2e54fd4beee0689`. The source pin is `3237c1496bb7566637d2bacf51c67d8c984d4e56`. The earlier [full 63-task independently verified baseline](https://github.com/SmitVadodariya/rattle/blob/38a00fd95f6150664628a9e70c869b90823b3639/universal/evidence/ordered-syntax-publication-v1/actual-full-syntax-51935778010/README.md) remains unchanged.

## Actual checkpoint and restored results

- Exact prior receipt, source identity, generated ordinary syntax driver, and original fully verified 31-normalization stopped manifest matched their earlier digests/bytes. That checkpoint was reused, avoiding a repeat of the 31 already completed normalizations. The remaining 32 actual normalizations completed successfully.
- After publishing the first 31 actual results, the runner stopped normally and saved an exact checkpoint covering **94 declarations** (all 63 Step modules and 31 result modules). Independent readback of the nested work archive verified **691** paths, 34,349,517 uncompressed file bytes, and all 628 semantic rows including 627 unchanged non-index rows against the prior full new-protocol manifest. All 63 raw normalization outputs were present; 32 result modules were intentionally absent. Partial index SHA-256 `dda0aaea8da1451aa954fe20f574a9acf53833f0277945a2d73cd787893fd11b`.
- A separate workflow step reopened the verified checkpoint in a fresh work directory/cache and published only the remaining 32 result modules. All 63 official result syntax checks passed.
- Independent comparison of retained partial state to final actual raw work confirmed every one of the **625 retained non-index semantic file byte arrays** unchanged. The newly complete archive has 723 verified paths, 38,690,481 uncompressed file bytes and 660 semantic records. Its complete raw work manifest SHA-256 is exactly the previously verified full syntax manifest `cbe3c87bf942bafe85019634d4bdb6d09de98bcf5d5d0e4b689240959e016ee8`. All 660 new-protocol semantic records and all 659 historical non-index records match; the raw final 126-declaration index matches prior actual bytes, SHA-256 `1a8f614859762d6c712c6e8a308615423d56a60692044f02bea5df09f8d4f5f1`.
- Seven benign validation controls against checkpoint metadata copies correctly rejected different baseline, changed manifest copy, wrong archive, wrong index, wrong plan, wrong publication count and wrong source identity. The historical exact-byte comparator still fails on the recorded legacy order as expected; neither it nor the original accepted historical reference was modified.

## Observed timings

| Bounded step | Span |
|---|---:|
| 32 new actual normalizations (prior 31 reused) | 37.448 s |
| First 31 publications | 31.182 s |
| 32 publications after restore | 32.118 s |
| All 63 official syntax result checks | 66.402 s |
| Graceful stop step (incl. exact checkpoint save) | 69.548 s |
| Restore and complete step (incl. final pack) | 99.532 s |
| Both CI command-group spans combined | 169.080 s |

These are the actual command-group timings, including bounded polling/orchestration and checkpoint work as applicable. The earlier 31 normalizations were restored, not rerun, so the timings are not comparable to a cold full syntax trial or a full compiler proof. All logged commands exited successfully with no configured cap stop. Archive size is not peak RAM/cache.

## Preserved exact files

The unmodified original small [receipt.zip](receipt.zip) contains 359 verified members, 217,356 bytes, SHA-256 `6522ed8750ba2d6533e3158494ca6d9df91e456fd4aca0c6c73e81b7166038ad`. [Raw CI job log](job.log) and [independent-verification.json](independent-verification.json) preserve each artifact member digest, completed/partial archive verification, raw comparison results and timings.

| Original work artifact | Actions ID | Original bytes | SHA-256 |
|---|---:|---:|---|
| Real partially published checkpoint | 17909035685 | 3,497,817 | `9f314035028df199d8fe3cf00a96741f1c720443a31efd6dbd0b3f5760575acb` |
| Real restored completed syntax work | 17909130417 | 3,901,710 | `84317447c2ef82905a74aaa26f4b113823dfb417a475ce5aefa499637ecf3a74` |

Both raw ZIPs passed exact size/SHA-256, outer CRC and full nested tar file/size/mode/digest readback. The owner's private Library copies, `Rattle-51939154183-partial-17909035685.zip` and `Rattle-51939154183-complete-17909130417.zip`, were independently preserved through the supported transfer and verified. Their original Actions artifact links are temporary; Git retains the original small receipt and the independently verified member and inner archive hashes without duplicating large files.

## Scope

This closes the controlled **graceful partial-publication recovery** gap for the actual ordinary syntax fixture and this separately versioned publication protocol. It neither establishes arbitrary crashes during writes nor a full compiler theorem. There was no later phase, target, assembly, code generation, or full-proof execution. Main, legacy comparator and historical checkpoint remain untouched. No further run was started by this evidence commit.
