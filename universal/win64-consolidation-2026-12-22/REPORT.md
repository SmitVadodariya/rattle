# Win64 Consolidation, Proof Verification, and Knowledge Improvements (2026-12-22)

- **Branch:** `exp/win64-consolidated-clean` (branched from `origin/main` `3237c1496bb7566637d2bacf51c67d8c984d4e56`; `main` untouched)
- **Compiler guard:** `git diff origin/main -- rattle/compiler/` is empty (Astra-verified compiler untouched)
- **Host / Toolchain:** `Linux devbox 6.18.65 #1-DevBox SMP PREEMPT_DYNAMIC @1795419406 x86_64 GNU/Linux`, `nightly-2026-08-15-x86_64-unknown-linux-gnu` (`rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`) via `antt/rust-toolchain.toml`, installed targets `x86_64-unknown-linux-gnu` and `x86_64-pc-windows-msvc`, Python `3.12.16` (Unicode `15.0.0`)
- **Scope:** 86 remote branches inventoried on `origin`; consolidated clean Win64 portability and `devloop.sh`-compliant changes from `exp/win64-*` without pulling experimental `arm64`, `rv64`, or `wasm` compiler branches

## Summary of Changes

1. **Judge Win64 backing and budget (`antt/kernels/judge/`)**
   - Inlined the Win32 `VirtualAlloc`/`VirtualFree`/`VirtualQuery`/Job/memory observation backend directly into `antt/kernels/judge/src/raw.rs` (`mod win32`), removing `raw/windows_eager.rs`, `windows_entry_probe.rs`, `static PAGE`, `static FIXTURE_PROFILE`, `thread_local! FIXTURE_ALLOC_ERROR`, and the `win-budget-preflight` feature.
   - Kept only one process-wide ledger static (`static BACKED: AtomicUsize = AtomicUsize::new(0);`) against the uniform `256 << 20` (256 MiB) ceiling, paralleling `proved`'s `HEAPS` ledger; updated `antt/devloop.sh` and `antt/docs/kernel/judge.md` to document and enforce that exact allowlist.
   - Reserved `WordPages` uncommitted tails with `PAGE_NOACCESS` instead of `PAGE_READWRITE`, committing only inside `grow()`.
   - Rewrote `antt/kernels/judge/src/windows_budget.rs` as pure safe Rust delegating Win32 queries to `raw`, raising `largest_heap` tiers up to `1 << 23` (111 MiB eager `Memory`) when `usable >= 160 MiB` so `Hand::task` `another()` overlap stays inside 256 MiB.
   - Cleaned `door.rs` (removed experimental large/semantic profile helpers and `RATTLE_WINDOWS_REPORT_RESO_LIMIT` stdout probe), replaced `windows_entry_probe.rs` with `windows_entry_tests.rs`, updated `raw/tests.rs` to use `win32::BACKING_CEILING`, removed redundant `use<>` in `heap_tables.rs`, replaced deprecated `fetch_update` with `try_update`, and gated Unix/test-only constructors (`Session::begin`, `Session::begin_with_terms`, `Globals::new`, `Terms::new`, `Words::new`, `Words::begin`, `roomy`) to clear Windows `dead_code` warnings.

2. **Proved-kernel Windows store backend (`antt/kernels/proved/store/`)**
   - Implemented `#[cfg(target_os = "windows")]` `VirtualAlloc` (`MEM_RESERVE`/`PAGE_NOACCESS`, incremental `MEM_COMMIT`/`PAGE_READWRITE`) and `VirtualFree` (`MEM_DECOMMIT`/`MEM_RELEASE`) in `src/raw.rs`, preserving the 48-bit address invariant and single-reservation `grow`/`reset` semantics without adding dependencies or statics.
   - Added `cfg!(any(miri, target_os = "windows"))` early return `None` in `src/hint.rs::room()`.

3. **Process-sys and Meter `unsafe` isolation (`antt/crates/antt-process-sys/`, `antt/crates/antt-meter/`)**
   - Wired feature-gated modules `directory_identity`, `native_lifecycle`, and new `memory_telemetry` (moved out of `antt-meter/src/win32.rs`) in `antt-process-sys/src/lib.rs`.
   - Added conservative Windows implementations of the five `process` functions: `exit_now` (`TerminateProcess` + `abort`), `exit_where_memory_ran_out` (documented no-op; never guesses OOM from UCRT exit codes), `no_huge_pages` (no-op), `is_a_background_job` (`false`), and `pid_alive` (`OpenProcess(SYNCHRONIZE)` + `WaitForSingleObject(0)` with RAII `CloseHandle`; only `ERROR_INVALID_PARAMETER` reports dead).
   - Restored `#![forbid(unsafe_code)]` in `antt-meter/src/lib.rs` with a Windows-only dependency on `antt-process-sys` (`memory-telemetry`), matching `devloop.sh`'s 6-crate `unsafe` allowlist.

4. **Consolidated Windows portability & bug fixes**
   - `antt/crates/antt-values/src/raw.rs`: inlined `win32` helpers, removed forbidden `OnceLock`, checked `layout.size() > isize::MAX`, gated unused `Cell` import on Windows.
   - `antt/crates/antt-elab/src/project/win32_leaf.rs`: Unicode superscript device names (`COM¹..³`, `LPT¹..³`) aligned with `windows_paths.py`.
   - `antt/crates/antt-elab/src/interface_file.rs`: mutex/error-combining fixes; `antt/crates/antt-elab/src/artifact.rs`: updated `SOURCE_STAMP_CRATES` assertion in `the_build_stamp_names_sources_and_executable` to include `antt-process-sys` (see Maintainer Note below).
   - `antt/crates/antt-elab/src/{project.rs,session/below.rs}`, `antt/crates/antt-process-sys/src/directory_identity.rs`, `antt/tools/agda2antt/src/{main.rs,portable_override.rs}`: temp-dir collision/cleanup fixes, `symlink_metadata` check, and dead inner `#[cfg(windows)]` removal.
   - Renamed reserved/forbidden paths (`con.rs` -> `constructors.rs`, `Con.antt` -> `__antt_win__.Con.antt`, `pushout_iso*.antt` -> `pushout_iso-star.override`).
   - Updated `antt/docs/debug-only-checks.md` for `reserve_win32.rs::release`, `native_lifecycle.rs::ProcessHandle::drop`, and `antt-values/src/raw.rs::release_region`.

5. **Error-solver & knowledge improvements (`skills/rattle/references/errors.md`)**
   - Added a concise solver decision table for `antt/lib/solver` (`ring`, `field`, `field_simp`, `linarith`, `nlinarith`, `normal`, `ideal`, `norm_num`, `order`, `tauto`) and `RattleFloats.Solve.{Rat,Real}` (`ring`, `lin`, `of_≡`/`to_≡`), grounded in the repository's module headers and examples.
   - Added checking/cache pitfalls documenting `rattle/logic/floats` (`--allow-native-ext nat,char,string`), the 9 Bazel-generated `RattleCallTable` projects, and fresh `--no-cache` + `antt-core --kernel both` verification.

> **Maintainer Note (`antt/crates/antt-elab/Cargo.toml`):** The inherited `[target.'cfg(windows)'.dependencies]` entry for `antt-process-sys` (`directory-identity` feature) causes `antt-elab/build.rs` to hash `antt-process-sys` into `SOURCE_STAMP_CRATES`. The failing test `artifact::header_tests::the_build_stamp_names_sources_and_executable` caught this drift and was updated in `artifact.rs:6512`. Per `antt/crates/antt-elab/Cargo.toml` lines 9–11, notify Rattle maintainers before landing this dependency change.

## Verification Results

All builds and tests below ran on **Linux (`x86_64-unknown-linux-gnu`)**; Windows entries are **cross-target `cargo check --target x86_64-pc-windows-msvc`**, **not** native Windows execution.

| Check | Result | Notes |
|---|---|---|
| `devloop.sh` Python gates | Pass | `places.py --check`: 104 lines in 95 items; `codes.py --check`, `words.py --check`, `american.py --check` all exit 0 |
| `devloop.sh` static gates | Pass | `judge`, `proved`, elaborator/values crates, `(address: WHY)`, `unsafe` allowlist (6 roots), dependency allowlist, `antt-core` isolation all pass |
| Win32 path scan (59,162 tracked paths) | Pass | `flagged={}`, `casefold_candidates=[]` |
| `cargo check --target x86_64-pc-windows-msvc -p antt-cli --lib` | Pass | 0 warnings, 0 errors |
| `cargo check --target x86_64-pc-windows-msvc -p antt-process-sys --all-features --all-targets` | Pass | 0 warnings, 0 errors |
| `cargo check --target x86_64-pc-windows-msvc` (13 non-`mimalloc` crates, `--all-targets`) | Pass | `antt-appendvec`, `antt-bytes`, `antt-terms`, `antt-values`, `antt-judge`, `antt-proved-store`, `antt-proved`, `antt-meter`, `antt-process-sys`, `antt-elab`, `antt-refiner`, `antt-tactics`, `antt-text`; 0 errors, 1 warning (`dead_code` on `SOURCE_STAMP_CRATES` in `antt-elab` test cfg) |
| `cargo check --target x86_64-pc-windows-msvc` (`agda2antt`, `antt`, `antt-core`, `antt-export`) | Blocked on Linux | Requires MSVC `lib.exe` to compile `libmimalloc-sys v0.1.49` (binary crates only; zero library blockers remain) |
| `cargo clippy --all-targets -- -D warnings` (8 modified Linux crates) | Pass | `antt-appendvec`, `antt-meter`, `antt-process-sys`, `antt-values`, `antt-judge`, `antt-proved-store`, `antt-elab`, `agda2antt`; exit 0 |
| Linux tests — Wave A (`logs/tests-wave-a-summary.txt`) | 172 passed, 0 failed | `antt-appendvec` (17+1+1), `antt-meter` (10), `antt-process-sys` (1), `antt-proved-store` (12), `antt-values` (10+26+2+4), `antt-judge` (22+2+29+2+32+1, `--test-threads=2`) |
| Linux tests — `antt-refiner` (`logs/tests-refiner-summary.txt`) | 20 passed, 0 failed | 9 unit + 11 `groups` |
| Linux tests — `antt-elab` targeted + stamp test (`logs/tests-elab-targeted-summary.txt`, `logs/tests-stamp-and-agda2antt-summary.txt`) | 0 failed (2 ignored) | `interface_file` (2), `win32_leaf` (2), `project::` (18), `session::below` (4), `tests::below` (41), `tests::ide` (117, 1 ignored), `tests::modules` (479, 1 ignored), `artifact::header_tests::the_build_stamp_names_sources_and_executable` (1). Full 6,384-test `antt-elab --lib` hit the 10-minute command timeout in `tests::filled` after failing the stamp test (now fixed and re-run) |
| Linux tests — `agda2antt` (`logs/tests-stamp-and-agda2antt-summary.txt`) | 176 passed, 0 failed | 174 unit (including 3 Win32 override portability tests) + 1 `deep_terms` + 1 `the_project_file_first` |
| Rebuilt release binaries (`logs/binaries.sha256`) | Built | `antt`: `f7278c2b290eb95d0cabafd06661ca2f3737d194e4b6bd7788ac6c7bc97ca6dc` (54M); `antt-core`: `1ab2f551c12b1836c1d22984bb94b549cc4833d084f3cb12c368e484f602529d` (6.3M) |
| Post-edit fresh `antt check` (`ANTT_CACHE_DIR=/tmp/win64-proof-fresh/cache`, `logs/*-summary.txt`) | All RC=0 | 7 `antt/lib*` libraries + `rattle/logic/floats` (`--allow-native-ext nat,char,string`: 902 modules, 17,352 decls) + `rattle/logic/typing` (1,239 modules, 22,647 decls) + `rattle/logic/swapping/tests` (1,295 modules, 24,285 decls) |
| Post-edit `antt-core --kernel both` (`logs/core-both/`) | RC=0 (`passed`) | 2,917 fresh `.oantt` modules, 29,105 native-ext items, 0-byte stderr; envelope validated via `verify-case.py` (`{"checked": 4, "missing": ["expected"], "outcome": "observed"}`) |

### Baseline Reference (pre-edit, commit `3237c1496`)

- 58 `rattle/logic` + `antt/port` projects checked: **48** exited 0 directly, **1** (`rattle/logic/floats`) exited 1 without `--allow-native-ext nat,char,string` and passed with it, **9** exited 2 due to missing Bazel-generated `build/call-table/src/Lib.antt` (`RattleCallTable`).
- Baseline `antt-core --kernel both`: `7,689` native-ext items on `antt/lib*` (`passed`), `52,301` native-ext items on full 4,957 `.oantt` cache (`passed`).

## Pending Tasks and Resolution Plan

1. **Native Windows Server 2025 CI build and 32/32 `antt_judge_runs` corpus:** Run `cargo test` on native Win64 MSVC (where `lib.exe` compiles `libmimalloc-sys`) against `exp/win64-consolidated-clean`, including ignored single-process tests in `windows_entry_tests.rs` and `raw/tests.rs`. Expected unblocker: `largest_heap = 1 << 23` at `usable >= 160 MiB` plus completed `proved-store` and `process-sys` Windows backends.
2. **One-line fix candidate in `rattle/logic/floats/antt-project.json`:** `rattle/logic/floats/antt-project.json` is the only manifest in `rattle/logic/` omitting `"char"` (and `"string"`), listing only `["nat"]` despite mounting `RattleSep` (`["nat", "char", "string"]`). Confirm whether Bazel passes flags or expects the manifest update before changing it.
3. **9 `RattleCallTable` test projects:** Generate `build/call-table/src/Lib.antt` via Bazel before running `checker/tests`, `generated/tests`, `guarantees/tests`, `linux/calls`, `linux/host`, `linux/host/tests`, `linux/table`, `reordering/tests`, and `statements/tests`.
4. **Full Rattle Stage 1–5 bootstrap / Compiler Verdict:** Requires an isolated x86-64/AVX2 Linux host with sufficient memory (beyond GitHub's 15 GiB standard runner limit) running `universal/run-baseline.sh --check` / `--run`.
5. **Python 3.13 Unicode check:** `antt/tools/invisible-characters/invisible_characters.py --check` expects Unicode `15.1.0` (Python 3.13), whereas this host has Python `3.12.16` (Unicode `15.0.0`); leave `invisible_table.rs` untouched until run under Python 3.13.
6. **`cargo fmt` follow-up and full 6,384-test `antt-elab --lib` run:** Inherited formatting diffs remain in several checked-out Win64 files (kept unchurned to preserve clean review diffs). Run `cargo fmt` and shard `antt-elab --lib` (e.g., `tests::faults`, `tests::filled`) on a faster runner before merging to `main`.
7. **Other target architectures (`arm64`, `rv64`, `wasm`):** Kept intentionally separate on their `exp/arm64-*` and `universal/{rv64,wasm,stage-five}-*` branches rather than mixed into this Win64 branch.
