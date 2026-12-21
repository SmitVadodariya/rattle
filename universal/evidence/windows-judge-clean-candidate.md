# Windows x64/MSVC Judge: clean integration assessment

**Decision: hold main.** Ordinary native Judge startup is proven for the workload below. The complete Windows command-line toolchain is not built; the clean candidate also fails an unchanged upstream release-policy gate. A larger-memory runner is not the fix for either result.

## Exact source and change boundary

- This is the user fork, not an upstream release. Main was `3237c1496bb7566637d2bacf51c67d8c984d4e56`; no merge/deployment. [Tested candidate](https://github.com/SmitVadodariya/rattle/commit/755c69f22d32bf734fa75b26e0af5a4d27de0871), [full diff](https://github.com/SmitVadodariya/rattle/compare/3237c1496bb7566637d2bacf51c67d8c984d4e56...755c69f22d32bf734fa75b26e0af5a4d27de0871): two commits, 40 paths, +3650/−128, 0 behind at preparation.
- The source research branch at `7fd4ceec7f48f992e4b0677b68325efdbc00cf26` was 190 commits / 191 paths ahead of the same main. Clean commit `d4c99903d6b12c45713b2f4c38ca9700c7d24b02` copied its exact `antt/` Git tree `1ce221b84ee76550123024901f665af5b15e6df2` without rewriting symlinks, source bytes or modes. Only two ordinary test drivers and a branch-specific read-only CI recipe were retained. Every other pre-existing top-level main tree/blob, including the Rattle compiler at tree `2000144385f657df9884c1502f07d23242dbbdf6`, was unchanged.
- Candidate's second commit adds one test-data-only attribute `antt/kernels/judge/tests/.gitattributes` for `*.core.antt text eol=lf`. It does not edit rule text, threshold, answer or kernel code. No non-Linux bootstrap or general correctness theorem is claimed. Use the tested commit, not a moving branch head.

## Ordinary startup and native corpus

[Clean candidate](https://github.com/SmitVadodariya/rattle/actions/runs/50847526245), then [candidate with fixture fix](https://github.com/SmitVadodariya/rattle/actions/runs/50848193063): Windows-2025 x64/MSVC in both default and feature/diagnostic builds, against Ubuntu 24.04. The actual normal linked public `Kernel::open()` was used, not a test constructor. Both Windows builds passed 28/28 original portable Door tests; Linux passed 29/29. All three matched the pinned four-frame SHA-256 `48f76a65e40c3d60e360d906d6504469b2406e49c93cddc398ee5dabb0431fcd`. Canonical wire tracing is a CI overlay on the original test driver, not a patched runtime.

The broader [pre-fix Windows run](https://github.com/SmitVadodariya/rattle/actions/runs/50847730174/job/156936282951) found zero of the 42 required declarations. Tracked blob unchanged: Windows checkout had converted 257 LF to CRLF; the upstream reader splits declarations on literal LF LF. In a [native before/after checkout and independent, non-overlaid test suite](https://github.com/SmitVadodariya/rattle/actions/runs/50848223136/job/156938008716):

|Measured checkout|File bytes|CRLF|LF LF occurrences|SHA-256|
|---|---:|---:|---:|---|
|Before|21517|257|0|81f49dbf7fad91b2e38c997f5ed30867908d2102c702baa4f5e95ab3e13ede8f|
|After (equal to original Git bytes)|21260|0|42|a865324486dd78656369511d4461437f3653883621365c6070c74d0189b92717|

Then both original rule tests passed (42 expected declarations; altered end rejected as specified), and the original public multi-session frame replay passed. No assertions, Rust test inputs or limits were loosened. The earlier green altered-end test alone was insufficient: on an empty collection it had no cases.

### Exact accepted observations from run 50848193063

Private commit is not resident RAM. The cap for the separate real aggregate Job test was 83,886,080 bytes, with 70,254,592 bytes committed by its sibling. The ordinary process-backed ceiling remains 256 MiB. The test exercised OS error 1455 and subsequent admission **without changing that Job's cap**. Actual logs:

**win64-ordinary (default)**

```text
ordinary_windows_proof=true feature_preflight=false commit_before=839680 commit_after_open=17854464 commit_with_door_only=18120704 commit_after_last_door=1507328
ordinary_windows_job_refusal=true ordinary_windows_job_recovery=true low_job=7102464 high_job=107765760 commit_after_refusal=823296 commit_after_admission=18157568 commit_after_retirement=1208320
test result: ok. 28 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 1.54s
native_words_stable_growth=true old_reader_preserved=true refused_growth_uncharged=true initial_backed=4259840 grown_backed=8454144 final_backed=0
ordinary_aggregate_job=true cap=83886080 sibling_native_commit=70254592 direct_os_rejection=1455 public_refused=true exact_same_job_recovered=true private_commit_before=876544 private_commit_after_rejected_startup=901120 private_commit_ready=18202624 private_commit_retired=1265664
```

**win64-ordinary (preflight)**

```text
ordinary_windows_proof=true feature_preflight=true commit_before=847872 commit_after_open=17858560 commit_with_door_only=18124800 commit_after_last_door=1691648
ordinary_windows_job_refusal=true ordinary_windows_job_recovery=true low_job=7086080 high_job=107749376 commit_after_refusal=811008 commit_after_admission=18092032 commit_after_retirement=1486848
test result: ok. 28 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 2.50s
native_words_stable_growth=true old_reader_preserved=true refused_growth_uncharged=true initial_backed=4259840 grown_backed=8454144 final_backed=0
ordinary_aggregate_job=true cap=83886080 sibling_native_commit=70254592 direct_os_rejection=1455 public_refused=true exact_same_job_recovered=true private_commit_before=892928 private_commit_after_rejected_startup=921600 private_commit_ready=18255872 private_commit_retired=1404928
```

**original-linux**

```text
test result: ok. 29 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 1.07s
/home/runner/work/_temp/linux.wire: OK
```

GitHub artifacts (30-day retention; observed IDs and ZIP digests):

- ordinary-pinned-linux: 17459175655, 1936 bytes, `sha256:7e84b7922abbc0335465aa1031bc3fdd8c1bab8c8ab6fbdb1ea5e964f5422ebf`.
- ordinary-win-preflight: 17459071146, 3299 bytes, `sha256:844f68eee0bc6f99a28c7ec0b39c789f35f8d62ae568bd3651e41335515e41cf`.
- ordinary-win-default: 17458985441, 3301 bytes, `sha256:188024036e8b2da27c9e90b85cabe41836e5d9cb52b1cb1a5204d96cef778901`.

## What still prevents release

1. [Actual upstream release-policy decision](https://github.com/SmitVadodariya/rattle/actions/runs/50848000205/job/156937227430): the unmodified global-state rule in [devloop.sh](https://github.com/SmitVadodariya/rattle/blob/755c69f22d32bf734fa75b26e0af5a4d27de0871/antt/devloop.sh#L436-L447) rejects native Windows process-wide accounting, geometry cache and test-only global state. The conflict is real, even though ordinary API tests pass. A counter per independently opened Kernel is *not* equivalent: concurrent Kernels would each have a fresh 256 MiB allowance. Do not remove the cap or suppress the check. The host/kernel ownership contract and lifetime have to be designed and reviewed, then tested with two or more independent opens, cancellation and recovery inside real OS budgets. No decision about that contract is made by this branch.
2. [Actual documented Windows consumer build](https://github.com/SmitVadodariya/rattle/actions/runs/50847730174/job/156936282376): `cargo build --release --locked --keep-going -p antt -p antt-core` failed in **antt-appendvec** (17 POSIX address/VM API compiler errors), **antt-meter** (Unix-only positioned file read), and **antt-process-sys** (7 platform-specific process, exit and signal errors). These are observed blockers, not an exhaustive list beyond the point compilation reached. A Windows-only file-read replacement does not supply real resident/available memory; current `run` treats absent readings as zero. Do not call that resource monitoring or expose an unmetered CLI as a fix. No native commands or Windows self-hosted Rattle compiler were produced.
3. [Independent original Linux Miri lane](https://github.com/SmitVadodariya/rattle/actions/runs/50848000205/job/156937228215) exercises the existing script, not a Windows Miri proof. A successful Linux memory-test receipt alone cannot clear the release-policy or Windows command-line gaps. Do not stamp a stale record as fresh without the completed script.
4. This work did not run the complete repository landing gate, the separate large-memory compiler proof or commit to main. Future reviews should start from the clean candidate, not merge 190 research commits wholesale.
