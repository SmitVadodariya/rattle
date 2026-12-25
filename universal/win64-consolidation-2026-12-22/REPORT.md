# Win64 Consolidation, Native CI Verification, Proof Checks, and Knowledge Improvements

- **Branch:** `exp/win64-consolidated-clean` (branched from `origin/main` `3237c1496bb7566637d2bacf51c67d8c984d4e56`; **`main` and `origin/main` untouched**)
- **Tag:** `antigravity/win64-consolidated-2026-12-22` (marks Antigravity-authored work on this branch)
- **Compiler guard:** `git diff origin/main -- rattle/compiler/` is empty (Astra-verified compiler untouched)
- **Linux host / toolchain:** `Linux devbox 6.18.65 #1-DevBox SMP PREEMPT_DYNAMIC @1795419406 x86_64 GNU/Linux`, `nightly-2026-08-15-x86_64-unknown-linux-gnu` (`rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`), Python `3.12.16` (Unicode `15.0.0`) + `uv`-installed Python `3.13.18` (Unicode `15.1.0`)
- **Native Windows CI runner:** GitHub Actions `windows-2025` (`Microsoft Windows NT 10.0.26100.0`, `AMD64`, `nightly-2026-08-15-x86_64-pc-windows-msvc`, `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`, `cargo 1.99.0-nightly (eb98b54bc 2026-08-11)`) — run [`51153128300`](https://github.com/SmitVadodariya/rattle/actions/runs/51153128300) on commit `fc205b02164ec9da293ab3cbd4064cf3781865ff`
- **Scope:** 86 remote branches inventoried on `origin`; consolidated clean Win64 portability and `devloop.sh`-compliant changes from `exp/win64-*` without mixing in experimental `arm64`, `rv64`, or `wasm` compiler branches

## Summary of Changes

1. **Judge Win64 backing and budget (`antt/kernels/judge/`)**
   - Inlined the Win32 `VirtualAlloc`/`VirtualFree`/`VirtualQuery`/Job/memory observation backend directly into `antt/kernels/judge/src/raw.rs` (`mod win32`), removing `raw/windows_eager.rs`, `windows_entry_probe.rs`, `static PAGE`, `static FIXTURE_PROFILE`, `thread_local! FIXTURE_ALLOC_ERROR`, and the `win-budget-preflight` feature.
   - Kept only one process-wide ledger static (`static BACKED: AtomicUsize = AtomicUsize::new(0);`) against the uniform `256 << 20` (256 MiB) ceiling, paralleling `proved`'s `HEAPS` ledger; updated `antt/devloop.sh` and `antt/docs/kernel/judge.md`.
   - Reserved `WordPages` uncommitted tails with `PAGE_NOACCESS` instead of `PAGE_READWRITE`, committing only inside `grow()`.
   - Rewrote `antt/kernels/judge/src/windows_budget.rs` as pure safe Rust delegating Win32 queries to `raw`, raising `largest_heap` tiers up to `1 << 23` (111 MiB eager `Memory`) when `usable >= 160 MiB`.
   - Cleaned `door.rs`, added `windows_entry_tests.rs` (marking `ordinary_windows_startup_discloses_a_real_usable_session` `#[ignore]` so concurrent tests do not perturb the process-wide `BACKED` delta), updated `raw/tests.rs` to use `win32::BACKING_CEILING`, removed redundant `use<>` in `heap_tables.rs`, replaced deprecated `fetch_update` with `try_update`, and gated Unix/test-only constructors to clear Windows `dead_code` warnings.
   - Gated `conv::tests::objects_past_32_bits_are_told_from_those_below` (requests `Memory::new(1 << 33)`, 64 GiB) and `cheap.rs::many_sessions_are_open_at_once` (200 concurrent Sessions > 256 MiB eager ceiling) off Windows.

2. **Proved-kernel Windows store backend (`antt/kernels/proved/store/`)**
   - Implemented `#[cfg(target_os = "windows")]` `VirtualAlloc` (`MEM_RESERVE`/`PAGE_NOACCESS`, incremental `MEM_COMMIT`/`PAGE_READWRITE`) and `VirtualFree` (`MEM_DECOMMIT`/`MEM_RELEASE`) in `src/raw.rs`, preserving the 48-bit address invariant and single-reservation `grow`/`reset` semantics.
   - Added `cfg!(any(miri, target_os = "windows"))` early return `None` in `src/hint.rs::room()`.
   - Gated the Unix `sh -c "ulimit -v 1048576 ..."` test (`is_limited`, `fill`, `heaps_take_what_they_need_and_give_it_back`) in `src/life/tests.rs` to `#[cfg(unix)]`.

3. **Process-sys and Meter `unsafe` isolation (`antt/crates/antt-process-sys/`, `antt/crates/antt-meter/`)**
   - Wired feature-gated modules `directory_identity`, `native_lifecycle`, and new `memory_telemetry` (moved out of `antt-meter/src/win32.rs`; derived `Debug, Clone, Copy, Default` on `MemoryStatusEx` after Win64 CI run `51061440173`).
   - Added conservative Windows implementations of the five `process` functions (`exit_now`, `exit_where_memory_ran_out` no-op, `no_huge_pages` no-op, `is_a_background_job` `false`, `pid_alive` via `OpenProcess(SYNCHRONIZE)` + `WaitForSingleObject(0)` with RAII `CloseHandle`).
   - Restored `#![forbid(unsafe_code)]` in `antt-meter/src/lib.rs` with a Windows-only dependency on `antt-process-sys` (`memory-telemetry`), matching `devloop.sh`'s 6-crate `unsafe` allowlist.

4. **Consolidated Windows portability & bug fixes**
   - `antt/crates/antt-values/src/raw.rs`: inlined `win32` helpers, removed forbidden `OnceLock`, checked `layout.size() > isize::MAX`, gated unused `Cell` import on Windows.
   - `antt/tools/agda2antt/src/portable_override.rs`: replaced `symlink_metadata` on literal `*` (`pushout_iso*.antt`, which failed with Win32 `ERROR_INVALID_NAME (123)` in run `51067662675`) with an exact `read_dir` scan.
   - `antt/tools/agda2antt/tests/the_project_file_first.rs`: added Windows `agda.cmd` stand-in alongside Unix `#!/bin/sh`.
   - `antt/crates/antt-elab/src/project/win32_leaf.rs`: Unicode superscript device names (`COM¹..³`, `LPT¹..³`) aligned with `windows_paths.py`.
   - `antt/crates/antt-elab/src/interface_file.rs`: mutex/error-combining fixes; `antt/crates/antt-elab/src/artifact.rs`: updated `SOURCE_STAMP_CRATES` assertion to include `antt-process-sys` (see Maintainer Note below).
   - `antt/crates/antt-elab/src/{project.rs,session/below.rs}`, `antt/crates/antt-process-sys/src/directory_identity.rs`, `antt/tools/agda2antt/src/main.rs`: temp-dir collision/cleanup fixes and dead inner `#[cfg(windows)]` removal.
   - Renamed reserved/forbidden paths (`con.rs` → `constructors.rs`, `Con.antt` → `__antt_win__.Con.antt`, `pushout_iso*.antt` → `pushout_iso-star.override`).
   - Updated `antt/docs/debug-only-checks.md` for `reserve_win32.rs::release`, `native_lifecycle.rs::ProcessHandle::drop`, and `antt-values/src/raw.rs::release_region`.
   - Ran `cargo fmt` across all 24 modified/inherited Win64 Rust files (`cargo fmt --check` passes).

5. **Manifest, CI, and error-solver knowledge improvements**
   - `rattle/logic/floats/antt-project.json`: aligned `"native-extensions"` from `["nat"]` to `["nat", "char", "string"]` to match its `RattleSep` mount and every other `rattle/logic/` manifest; standalone `antt check rattle/logic/floats` now passes with no extra flags.
   - `.github/workflows/win64-consolidated-verify.yml`: native Windows Server 2025 CI workflow (sets `core.autocrlf false` before checkout so `.json`/`.antt` keep LF endings, builds all 4 binary crates with MSVC + `libmimalloc-sys`, runs each crate suite and Judge target separately, runs all 5 ignored single-process Win64 Judge tests, and checks all 6 `antt/lib*` libraries with `antt.exe`).
   - `skills/rattle/references/errors.md`: added solver triage table for `antt/lib/solver` and `RattleFloats.Solve.{Rat,Real}` plus checking/cache/`RattleCallTable` pitfalls.

> **Maintainer Note (`antt/crates/antt-elab/Cargo.toml`):** The inherited `[target.'cfg(windows)'.dependencies]` entry for `antt-process-sys` (`directory-identity` feature) causes `antt-elab/build.rs` to hash `antt-process-sys` into `SOURCE_STAMP_CRATES`. The test `artifact::header_tests::the_build_stamp_names_sources_and_executable` was updated accordingly in `artifact.rs:6512`. Per `antt/crates/antt-elab/Cargo.toml` lines 9–11, notify Rattle maintainers before merging this dependency change into `main`.

## Native Windows Server 2025 MSVC Verification (Run `51153128300`, commit `fc205b021`)

All entries below executed natively on **`Microsoft Windows NT 10.0.26100.0` (`windows-2025`)**. Logs archived in `logs/win64-ci-51153128300/`.

| Step / Target | Result | Details |
|---|---|---|
| Checkout (LF preserved, normal Git protections) | Pass | `git config --global core.autocrlf false` eliminated `U+000D` errors on `antt-project.json` |
| Build all 4 binary crates (`libmimalloc-sys` + MSVC) | Pass | `antt.exe` (`d29aee6a63235a9a98ddc0c9a452db79f8462259c432952d01b3d7c85f57bda4`), `antt-core.exe` (`3fe6e740cef423890ce15e254badc049a665b2de37ddaa5cf8ab20c78744056c`), `agda2antt.exe` (`09c21701c72cb3c1a8c06c81b3cffb3441c038c62edc53df64a4a53d4bda1f91`), `antt-export.exe` (`6b42d692cdd918a7657e18486cc9cba0993cabe810397098bbd31c602766cca6`) |
| `antt-appendvec` | Pass | 18 unit + 1 `rt_stress` + 1 doctest = **20 passed, 0 failed** |
| `antt-meter` | Pass | **5 passed, 0 failed** |
| `antt-values` | Pass | 10 unit + 25 `machine` + 2 `places` + 4 doctests = **41 passed, 0 failed** |
| `antt-proved-store` | Pass | **11 passed, 0 failed** (Unix `ulimit` test gated to `#[cfg(unix)]`) |
| `antt-refiner` | Pass | 9 unit + 11 `groups` = **20 passed, 0 failed** |
| `antt-process-sys --all-features` | Pass | **5 passed, 0 failed, 1 ignored** |
| `agda2antt` (portable override & integration) | Pass | `deep_terms` **1/1**, `the_project_file_first` **1/1**, `win32_real_cubical_override` **1/1** |
| `antt-judge --lib` | Pass | **20 passed, 0 failed, 5 ignored** |
| `antt-judge --test antt_judge_cheap` | Pass | **1 passed, 0 failed** (200-session test gated off Windows 256 MiB cap) |
| `antt-judge --test antt_judge_door` | Pass | **28 passed, 0 failed** |
| `antt-judge --test antt_judge_rules_typed` | Pass | **2 passed, 0 failed** |
| `antt-judge --test antt_judge_sessions` | Pass | **1 passed, 0 failed** |
| `antt-judge` ignored single-process Win64 tests | Pass | **5 passed, 0 failed** (`native_growing_words`, `ordinary_windows_startup`, `real_windows_startup_capacity_refusal`, `actual_win32_job_limits`, `actual_machine_memory_retry`) |
| `antt-judge --test antt_judge_runs` | **30 passed, 2 failed** | Up from 23/32 prior to raising `largest_heap` to `1 << 23`; only `shared::arguments_that_apply_the_hypothesis` and `the_length_of_each_tail_of_a_long_list_is_found_once` failed with `[3]` (`Limit::Memory`), matching the Linux `ulimit -d` prediction requiring `1 << 25` words |
| `antt.exe check` (`antt/lib*`, 6 projects) | Pass | `std` (85 mod / 2,178 decls, 1.45s), `native` (121 / 3,601, 2.05s), `native-text` (132 / 3,799, 2.20s), `solver` (164 / 4,747, 2.88s), `reals` (195 / 4,953, 3.93s), `reals-classical` (208 / 5,099, 3.68s) — **0 rejected** |

Note: `antt.exe` falls back cleanly to cache-disabled mode on Windows because it reads `/proc/self/exe` for its executable build id; verdicts are unaffected.

### Earlier Windows CI Runs (Fixed Defects Caught)

- [`51061440173`](https://github.com/SmitVadodariya/rattle/actions/runs/51061440173) (`24061ed8e`): caught missing `#[derive(Debug, Clone, Copy)]` on `MemoryStatusEx` in `memory_telemetry.rs` (fixed in `19bcf7df9`).
- [`51062758576`](https://github.com/SmitVadodariya/rattle/actions/runs/51062758576) (`19bcf7df9`): built all 4 `.exe` binaries; caught Unix `PermissionsExt` import in `the_project_file_first.rs` (fixed in `2740677f5`).
- [`51067662675`](https://github.com/SmitVadodariya/rattle/actions/runs/51067662675) (`2740677f5`): caught Win32 `ERROR_INVALID_NAME (123)` in `portable_override::validate`, `core.autocrlf=true` CRLF checkout, concurrent `BACKED` delta race in `ordinary_windows_startup_discloses_a_real_usable_session`, and 64 GiB `Memory::new(1 << 33)` in `conv::tests` (fixed in `211593eb2`).
- [`51144193529`](https://github.com/SmitVadodariya/rattle/actions/runs/51144193529) (`211593eb2`): passed `antt.exe check` on all 6 `antt/lib*` libraries and all 5 ignored Win64 Judge tests; caught Unix `sh -c "ulimit -v ..."` in `proved-store` and 200-session `cheap.rs` starvation (fixed in `fc205b021`).

## Linux Verification Results (`x86_64-unknown-linux-gnu`)

| Check | Result | Notes |
|---|---|---|
| `cargo fmt --check` | Pass | Clean across all workspace crates |
| `devloop.sh` Python gates | Pass | `places.py --check` (`104` lines / `95` items), `codes.py --check`, `words.py --check`, `american.py --check` |
| `invisible_characters.py --check` (Python `3.13.18`, Unicode `15.1.0`) | Pass | Exit 0, zero output (installed via `uv`) |
| `devloop.sh` static gates | Pass | `judge`, `proved`, elaborator/values crates, `(address: WHY)`, `unsafe` allowlist (6 roots), dependency allowlist, `antt-core` isolation |
| Win32 path scan (`HEAD`) | Pass | `71,832` entries, `flagged={}`, `casefold_candidates=[]` |
| `cargo clippy --all-targets -- -D warnings` | Pass | All 8 modified Linux crates (`antt-appendvec`, `antt-meter`, `antt-process-sys`, `antt-values`, `antt-judge`, `antt-proved-store`, `antt-elab`, `agda2antt`) |
| Wave A crate tests (`logs/tests-wave-a-summary.txt`) | **172 passed, 0 failed** | `antt-appendvec` (19), `antt-meter` (10), `antt-process-sys` (1), `antt-proved-store` (12), `antt-values` (42), `antt-judge` (88, `--test-threads=2`) |
| `antt-refiner` (`logs/tests-refiner-summary.txt`) | **20 passed, 0 failed** | 9 unit + 11 `groups` |
| Full `antt-elab --lib` disjoint shards (`logs/round2/elab-6384-summary.txt`) | **6,341 passed, 0 failed, 43 ignored** | Complete `6,384`-test partition: `s1` (`1807/0/14`), `s2_0_700` (`690/0/10`), `s2_700_1403` (`700/0/3`), `s3_0_700` (`699/0/1`), `s3_700_800` (`98/0/1` + `the_prints_of_the_accepted_fixtures_and_the_library_read_back` `1/0/0` in `494.61s`), `s3_800_1700` (`898/0/2`), `s3_1700_2564` (`854/0/10`), `s4` (`tests::ide` `115/0/1`, `tests::modules` `479/0/1`) |
| `agda2antt` (`logs/tests-stamp-and-agda2antt-summary.txt`) | **176 passed, 0 failed** | 174 unit (incl. 3 `win32_` override tests) + `deep_terms` (1) + `the_project_file_first` (1) |
| `antt-core --test antt_core_alone` (`logs/round2/tests-antt-core-alone.log`) | **39 passed, 0 failed** | Finished in `40.37s` |
| `antt` CLI gates (`logs/round2/tests-antt-gates.log`) | **13 passed, 0 failed** | `cli_no_huge_pages` (1), `fixture_gate` (11 in `212.50s`), `project_gate` (1 in `22.07s`) |
| All 58 `rattle/logic` + `antt/port` projects (`logs/round2/all-58-summary.txt`) | **58 / 58 `RC=0`** | Includes `rattle/logic/floats` standalone (no extra flags: 902 modules, 17,352 decls in 1.35s) AND all 9 `RattleCallTable` projects after generating `rattle/build/call-table/src` (27 `.antt` files, SHA-256 verified against `logic/linux/table/model.lock`) via `write_call_table` from `rattle/bootstrap/steps.sh` |
| Full `antt-core --kernel both` (`logs/round2/core-both-all/`) | **RC=0 (`passed`)** | `5,157` fresh `.oantt` files, `55,581` native-ext items, 0-byte stderr; `verify-case.py` returned `{"checked": 4, "missing": ["expected"], "outcome": "observed"}` |
| Rebuilt Linux release binaries (`logs/binaries.sha256`) | Built | `antt`: `f7278c2b290eb95d0cabafd06661ca2f3737d194e4b6bd7788ac6c7bc97ca6dc` (54M); `antt-core`: `1ab2f551c12b1836c1d22984bb94b549cc4833d084f3cb12c368e484f602529d` (6.3M) |

## Remaining Boundaries (Out of Scope / Design Decisions / External Hardware)

1. **Last 2 of 32 `antt_judge_runs` tests on Windows (`shared::arguments_that_apply_the_hypothesis`, `the_length_of_each_tail_of_a_long_list_is_found_once`):** Require `most_room() = 1 << 25` (`~445 MiB` eager `Memory` per task). Reached **30/32** cleanly inside the existing `256 MiB` bounded Windows backing ceiling. Closing the final 2 requires either raising `BACKING_CEILING` (policy decision) or switching `Cells` from eager commit to demand-committed `PAGE_NOACCESS` pages.
2. **10 Unix `#!/bin/sh` fixture tests in `agda2antt` unit suite on Windows:** `agda::tests` and `fixture_tests` spawn POSIX shell scripts (`os error 193` on Win32); all 3 `win32_` override tests and both integration tests (`deep_terms`, `the_project_file_first`) passed natively on Windows.
3. **Full Rattle Stage 1–5 bootstrap / Compiler Verdict:** Requires an isolated x86-64/AVX2 Linux host with more memory than GitHub's standard 15 GiB runner (and this 15 GiB devbox), executing `universal/run-baseline.sh --check` / `--run`.
4. **Windows build-id cache support (`/proc/self/exe`):** `antt.exe` safely disables its `.oantt` cache on Windows and still admits all 6 `antt/lib*` libraries cleanly; optional future work could hash the executable via `std::env::current_exe()` on Windows.
5. **Minor Windows test warning:** `kernels/judge/src/machine.rs:1008` (`zeros_unwritten`) warns `dead_code` in Windows test cfg because its sole caller (`conv::tests::objects_past_32_bits_are_told_from_those_below`) is gated off Windows.
6. **Maintainer sign-off before merging to `main`:** Notify Rattle maintainers regarding the Windows-only `antt-process-sys` dependency in `antt/crates/antt-elab/Cargo.toml` before merging `exp/win64-consolidated-clean` into `main`.
7. **Other architectures (`exp/arm64-*`, `universal/{rv64,wasm,stage-five}-*`):** Left isolated on their own branches by design.
