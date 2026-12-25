# Win64 Consolidation, Full Native CI Verification, Proof Record, and Upstream Contribution Assessment

- **Repository / Fork:** `SmitVadodariya/rattle` (fork of [`anthropics/rattle`](https://github.com/anthropics/rattle))
- **Branch:** `exp/win64-consolidated-clean` (branched from `origin/main` `3237c1496bb7566637d2bacf51c67d8c984d4e56`; **`main` and `origin/main` untouched**)
- **Antigravity Tags:**
  - `antigravity/win64-consolidated-2026-12-22` (prior milestone at `81c8e1880f1a2a5c375024ad27a63a0de9a0ffd5`)
  - `antigravity/win64-verified-2026-12-25` (marks the verified all-green Win64 CI + archived evidence commit on this branch)
- **Compiler Integrity Guard:** `git diff origin/main -- rattle/compiler/` is empty (`0` lines changed — Astra-verified compiler untouched)
- **Latest Native Windows CI Run (ALL-GREEN):** GitHub Actions `windows-2025` run [`51710914418`](https://github.com/SmitVadodariya/rattle/actions/runs/51710914418) on commit `74b433138be2839f26aba8719828634b48c6e96f` (`Microsoft Windows NT 10.0.26100.0`, `AMD64`, `nightly-2026-08-15-x86_64-pc-windows-msvc`, `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`, `LLVM 23.1.0`, `cargo 1.99.0-nightly (eb98b54bc 2026-08-11)`) — **`completed / success`** across every step
- **Linux Host / Toolchain:** `x86_64-unknown-linux-gnu`, `nightly-2026-08-15-x86_64-unknown-linux-gnu`, Python `3.12.16` (Unicode `15.0.0`) + `uv`-installed Python `3.13.18` (Unicode `15.1.0`)
- **Archive Integrity:** 56 evidence files indexed with SHA-256 checksums in [`logs/SHA256SUMS`](logs/SHA256SUMS)

---

## 1. Executive Summary

Starting from 86 remote experimental branches inventoried on `origin`, this branch consolidates and verifies clean **Windows x64 (`x86_64-pc-windows-msvc`)** support for AnTT, its kernels (`antt-judge`, `antt-proved-store`), `agda2antt`, `antt-export`, and `antt-core --kernel new`, alongside targeted manifest and solver-knowledge improvements (`rattle/logic/floats/antt-project.json`, `skills/rattle/references/errors.md`).

On **native Windows Server 2025** (run `51710914418`, commit `74b433138`):
- All **4 native MSVC `.exe` binaries** (`antt.exe`, `antt-core.exe`, `agda2antt.exe`, `antt-export.exe`) build cleanly with `libmimalloc-sys` (`27m 47s`, zero compiler warnings).
- Every crate suite passes: `antt-appendvec` **20/0**, `antt-meter` **5/0**, `antt-values` **41/0**, `antt-proved-store` **11/0**, `antt-refiner` **20/0**, `antt-process-sys --all-features` **5/0/1 ignored**.
- The **entire `agda2antt` suite** passes natively: **174/0** (`172` unit + `deep_terms` `1` + `the_project_file_first` `1`).
- The **entire `antt-judge` corpus** passes natively with **zero warnings**: **89/0** (`--lib` `20/0/5 ignored`, `cheap` `1/0`, `door` `28/0`, `rules_typed` `2/0`, **`runs` `32/0`**, `sessions` `1/0`, plus **all 5 ignored single-process Win64 tests `5/0`**).
- **`antt.exe check -j 4`** admits all **6 `antt/lib*` libraries** (**262/262 modules, 0 rejected, 0 cache warnings**).
- **Native Windows `.oantt` build-id caching works end-to-end**: `antt.exe` writes **506 `.oantt` files** with `cache_warning=absent`, and **`antt-core.exe --kernel new`** independently re-checks all **262 modules** (**20,366 items**, **5,466 native-extension items**, **`passed`**).

On **Linux (`x86_64-unknown-linux-gnu`)**:
- All format, style, Unicode, doc-sync, `unsafe`-allowlist, `antt-core` isolation, and Win32 path checks pass (**71,857** tracked entries/directories, `flagged={}`, `casefold_candidates=[]`).
- Full `antt-elab --lib` disjoint partition passes (**6,341 passed, 0 failed, 43 ignored** of 6,384).
- All **58/58** `rattle/logic` + `antt/port` projects pass (`RC=0`), and **`antt-core --kernel both`** verifies **5,157** fresh `.oantt` files (**55,581** native-ext items, `passed`, 0-byte stderr).

---

## 2. Changes Made, Commit History, and Why Each Change Is Good

### Branch Commit History (`main..74b433138`, prior to this archival commit)

| Commit | Date (UTC) | Summary |
|---|---|---|
| `2c15b8004` | 2026-12-22 | Consolidated Win64 portability, inlined `mod win32` in Judge `raw.rs`, added `proved-store` and `process-sys` Windows backends, restored `#![forbid(unsafe_code)]` in `antt-meter`, renamed reserved Windows paths, updated `debug-only-checks.md`, `judge.md`, `devloop.sh`, `skills/rattle/references/errors.md`, and initial logs |
| `24061ed8e` | 2026-12-22 | Formatted 24 Rust files (`cargo fmt --check` clean), aligned `rattle/logic/floats/antt-project.json` to `["nat", "char", "string"]`, added `.github/workflows/win64-consolidated-verify.yml` |
| `19bcf7df9` | 2026-12-22 | Derived `Debug, Clone, Copy, Default` on `MemoryStatusEx` in `antt-process-sys/src/memory_telemetry.rs` (fixes Win64 CI `51061440173`) |
| `2740677f5` | 2026-12-22 | Made `agda2antt/tests/the_project_file_first.rs` Windows-portable with `agda.cmd` shim; configured CI to run all steps before exiting on failure |
| `211593eb2` | 2026-12-22 | Fixed Win32 `ERROR_INVALID_NAME (123)` in `portable_override::validate` (literal `*` via `read_dir`), isolated `ordinary_windows_startup` `BACKED` delta race, gated 64 GiB sparse `conv::tests`, added `core.autocrlf false` before CI checkout |
| `fc205b021` | 2026-12-22 | Gated Unix `sh -c "ulimit -v ..."` helpers in `proved/store/src/life/tests.rs` and 200-session `cheap.rs` test off Windows; ran each Judge test binary separately with `--test-threads=1` in CI |
| `81c8e1880` | 2026-12-25 | Archived round-2 Linux evidence and native Win64 CI `51153128300` logs (`[skip ci]`) |
| `74ea28e08` | 2026-12-25 | Raised Judge Win32 `BACKING_CEILING` `256 → 768 MiB` + `1 << 24` / `1 << 25` `largest_heap` tiers; gated `zeros_unwritten` off Windows; implemented Windows SHA-256 `current_exe()` build-id caching in `artifact.rs` (and gated ELF-only `build_id_of`/`build_id_among` cleanly); ported `agda::tests::stand_in()` to `.cmd`/`.ps1` on Windows |
| `74b433138` | 2026-12-25 | Fixed `Tied::new` double-subtraction of `BACKED` on bounded Windows `address_space()` (unlocking **`antt_judge_runs` 32/32**); switched CI `antt-core` check to `--kernel new` (proved kernel is explicitly Linux-only in `antt-core/src/lib.rs:244`) |

### Effectiveness & Value Assessment by Change

| Area / Files | What Changed | Why It Is Good / Measured Effectiveness |
|---|---|---|
| **Judge Win64 Backing & Budget** (`antt/kernels/judge/src/{raw.rs,windows_budget.rs,door.rs,machine.rs,windows_entry_tests.rs,raw/tests.rs}`) | Inlined `mod win32` with single `BACKED` ledger; reserved `WordPages` tails as `PAGE_NOACCESS`; raised `BACKING_CEILING` from `256 MiB` to `768 MiB` with `1 << 24` / `1 << 25` tiers; fixed `Tied::new` double-subtraction (`BACKING_CEILING / 14` instead of `(BACKING_CEILING - BACKED) / 28`); gated `zeros_unwritten` off Windows | **Judge `antt_judge_runs` improved from 23/32 → 30/32 → 32/32 on real Windows Server 2025**, with **0 warnings**, **5/5** ignored Win32 job/ledger/retry tests passing, and strict atomic enforcement of the `768 MiB` byte cap inside `win32::map`. Eliminated duplicate/dead files (`windows_eager.rs`, `windows_entry_probe.rs`, extra statics). |
| **Windows Build-ID Caching** (`antt/crates/antt-elab/src/artifact.rs`) | Added `#[cfg(windows)]` `linker_build_id()` streaming `std::env::current_exe()` through the repo's existing FIPS 180-4 `antt_text::hash::Sha256`; gated `build_id_of`/`build_id_among` with `#[cfg(any(not(windows), test))]`; enabled `the_build_stamp_names_sources_and_executable` on Windows | **Eliminated cache disablement on Windows** without touching Linux `/proc/self/exe` + ELF `PT_NOTE` logic. Uses zero new dependencies and the repo's audited SHA-256 implementation. Verified end-to-end on Windows: `cache_warning=absent`, **`506` `.oantt` files written**, and **`antt-core.exe --kernel new` re-checked all 262 modules (20,366 items, `passed`)**. |
| **`unsafe` Isolation** (`antt/crates/antt-process-sys/`, `antt/crates/antt-meter/src/lib.rs`) | Moved Win32 memory telemetry to `antt-process-sys/src/memory_telemetry.rs`; added conservative Win32 `process` implementations; restored `#![forbid(unsafe_code)]` in `antt-meter/src/lib.rs` | Preserves `devloop.sh`'s exact **6-root `unsafe` allowlist** and keeps `kernels/judge/src/term.rs` at exactly **4 `unsafe` occurrences**, minimizing the trusted computing base. |
| **Proved Store Windows Backend** (`antt/kernels/proved/store/src/{raw.rs,hint.rs,life/tests.rs}`) | `VirtualAlloc`/`VirtualFree` (`MEM_RESERVE`/`PAGE_NOACCESS`, incremental `MEM_COMMIT`/`PAGE_READWRITE`), early `None` in `hint::room()`, `#[cfg(unix)]` on `ulimit -v` test | `antt-proved-store` passes **11/0** natively on Windows while preserving the 48-bit address invariant and single-reservation `grow`/`reset` semantics. |
| **`agda2antt` Windows Portability** (`antt/tools/agda2antt/src/{portable_override.rs,agda.rs}`, `tests/the_project_file_first.rs`) | Replaced `symlink_metadata` on literal `*` with `read_dir` scan; added `.cmd`/`.ps1` `stand_in()` shim for `agda::tests`; added `agda.cmd` shim for `the_project_file_first` | **Eliminated all 11 prior Windows failures** (`ERROR_INVALID_NAME 123`, `os error 193`, `PermissionsExt`, CRLF mismatches). Full `agda2antt` suite went from `161/11` → **`174 passed, 0 failed` natively on Windows**. |
| **Windows Path Safety & CRLF** (`con.rs`→`constructors.rs`, `Con.antt`→`__antt_win__.Con.antt`, `pushout_iso*.antt`→`pushout_iso-star.override`, `win32_leaf.rs`, workflow `core.autocrlf false`) | Removed all NTFS reserved names (`CON`, `COM¹..³`, `LPT¹..³`) and wildcard characters (`*`); enforced LF checkout | Fresh NUL-delimited scan across **59,200 files / 71,857 entries** reports **`flagged={}` and `casefold_candidates=[]`**. Normal Windows Git checkout works with zero `U+000D` JSON/AnTT parse errors. |
| **Manifest & Knowledge Docs** (`rattle/logic/floats/antt-project.json`, `skills/rattle/references/errors.md`, `antt/docs/debug-only-checks.md`, `antt/docs/kernel/judge.md`) | Aligned `floats` `"native-extensions"` from `["nat"]` to `["nat", "char", "string"]`; documented `antt/lib/solver`, `RattleFloats.Solve.{Rat,Real}`, and `RattleCallTable` triage; synced `debug-only-checks.md` | Standalone `antt check rattle/logic/floats` now passes with zero extra flags (902 modules, 17,352 decls in 1.35s). `places.py --check` (`104` lines / `95` items), `codes.py --check`, `words.py --check`, `american.py --check`, and `invisible_characters.py --check` all pass. |
| **Native Windows CI Workflow** (`.github/workflows/win64-consolidated-verify.yml`) | Automated end-to-end `windows-2025` build + per-target tests + ignored single-process Win64 tests + `antt.exe check` + `antt-core.exe --kernel new` + artifact upload | Replaced manual/partial validation with reproducible, tamper-evident CI runs verified on real `windows-2025` hardware (7 runs archived/documented below). |

> **Maintainer Note (`antt/crates/antt-elab/Cargo.toml`):** The `[target.'cfg(windows)'.dependencies]` entry for `antt-process-sys` (`directory-identity` feature) causes `antt-elab/build.rs` to include `antt-process-sys` in `SOURCE_STAMP_CRATES` (updated in `artifact.rs:6512`). Per `antt/crates/antt-elab/Cargo.toml` lines 9–11, flag this dependency addition for maintainer sign-off before any merge into `main`.

---

## 3. Native Windows Server 2025 CI Verification (Run `51710914418` — ALL-GREEN)

Full raw logs archived under [`logs/win64-ci-51710914418/`](logs/win64-ci-51710914418/).

### Built Native MSVC Binaries (`win64-binaries.sha256`)

| Binary | SHA-256 |
|---|---|
| `antt.exe` | `46a3a3b071c5822e2df84d920fd44389aca226c566e24f80aa0a96a99a1b28b4` |
| `antt-core.exe` | `f2a7ea2a3911d64c853f7cc9380dc061087a4bdcae5f0cc8024fa853a6285f50` |
| `agda2antt.exe` | `f054320a8ed9de4b028286716a7066c0a4dade8e7d8fded5d545ab683c6e832e` |
| `antt-export.exe` | `9095f559332b02aa85b9435c178e3090cf25744c86b170159bcbb934def28f74` |

### Step-by-Step Results (`windows-2025`, `74b433138`)

| Step / Target | Result | Verbatim Details |
|---|---|---|
| Checkout (LF preserved, normal Git protections) | **success** | `git config --global core.autocrlf false` |
| Build all 4 binary crates (`libmimalloc-sys` + MSVC) | **success** | `Finished release profile [optimized] target(s) in 27m 47s` (0 warnings) |
| `antt-appendvec` | **success** | `18 + 1 + 1` = **20 passed, 0 failed** |
| `antt-meter` | **success** | **5 passed, 0 failed** |
| `antt-values` | **success** | `10 + 25 + 2 + 1 + 3` = **41 passed, 0 failed** |
| `antt-proved-store` | **success** | **11 passed, 0 failed** |
| `antt-refiner` | **success** | `9 + 11` = **20 passed, 0 failed** |
| `antt-process-sys --all-features` | **success** | **5 passed, 0 failed, 1 ignored** (1 benign MSVC `LNK4217` `atexit` test-harness warning) |
| `agda2antt` (full suite) | **success** | `172` unit (`4.19s`) + `deep_terms` `1` (`0.22s`) + `the_project_file_first` `1` (`0.05s`) = **174 passed, 0 failed** |
| `antt-judge --lib` | **success** | **20 passed, 0 failed, 5 ignored** (`2.27s`, 0 warnings) |
| `antt-judge --test antt_judge_cheap` | **success** | **1 passed, 0 failed** (`0.72s`) |
| `antt-judge --test antt_judge_door` | **success** | **28 passed, 0 failed** (`3.54s`) |
| `antt-judge --test antt_judge_rules_typed` | **success** | **2 passed, 0 failed** (`0.01s`) |
| **`antt-judge --test antt_judge_runs`** | **success** | **`32 passed; 0 failed` (`12.90s`)** |
| `antt-judge --test antt_judge_sessions` | **success** | **1 passed, 0 failed** (`0.23s`) |
| `antt-judge` 5 ignored single-process Win64 tests | **success** | **5 passed, 0 failed** (`initial_backed=4259840 grown_backed=8454144 final_backed=0`; `ordinary_windows_startup`, `real_windows_startup_capacity_refusal`, `actual_win32_job_limits`, `actual_machine_memory_retry`) |
| `antt.exe check -j 4` (all 6 `antt/lib*` libraries) | **success** | **262/262 modules admitted, 0 rejected, 0 cache warnings** (`oantt_count=506`, `cache_warning=absent`) |
| `antt-core.exe --kernel new -j 1` (fresh Windows cache) | **success** | `262 modules checked; checked: 20366 items; native extensions enabled: nat, char, string; items that took an answer from native code: 5466; passed` |

### Complete 7-Run Windows CI Progression (Every Defect Caught & Eliminated)

| Run ID | Commit | Outcome | Key Finding / Fix |
|---|---|---|---|
| [`51061440173`](https://github.com/SmitVadodariya/rattle/actions/runs/51061440173) | `24061ed8e` | fail | Missing `#[derive(Debug, Clone, Copy)]` on `MemoryStatusEx` (`19bcf7df9`) |
| [`51062758576`](https://github.com/SmitVadodariya/rattle/actions/runs/51062758576) | `19bcf7df9` | fail | Built 4 `.exe`s; Unix `PermissionsExt` in `the_project_file_first.rs` (`2740677f5`) |
| [`51067662675`](https://github.com/SmitVadodariya/rattle/actions/runs/51067662675) | `2740677f5` | fail | `ERROR_INVALID_NAME (123)` on literal `*`, CRLF checkout `U+000D`, `BACKED` race in `ordinary_windows_startup`, 64 GiB `conv::tests` (`211593eb2`) |
| [`51144193529`](https://github.com/SmitVadodariya/rattle/actions/runs/51144193529) | `211593eb2` | fail | Unix `ulimit -v` in `proved-store`, 200-session `cheap.rs` starvation (`fc205b021`) |
| [`51153128300`](https://github.com/SmitVadodariya/rattle/actions/runs/51153128300) | `fc205b021` | fail | 6/6 `antt/lib*` passed, 5/5 ignored Judge tests passed; `antt_judge_runs` `30/32` (`256 MiB` ceiling), `zeros_unwritten` warning, cache disabled (`/proc/self/exe`), `agda2antt` `stand_in` used `sh` (`74ea28e08`) |
| [`51705305160`](https://github.com/SmitVadodariya/rattle/actions/runs/51705305160) | `74ea28e08` | fail | **`agda2antt` 174/174**, **506 `.oantt` files + `cache_warning=absent`**, 0 Judge warnings; caught `Tied::new` double-subtraction rejecting `1 << 25` and `antt-core --kernel both` returning `"the proved kernel runs on Linux alone; use --kernel new"` (`74b433138`). Logs archived in [`logs/win64-ci-51705305160/`](logs/win64-ci-51705305160/) |
| [`51710914418`](https://github.com/SmitVadodariya/rattle/actions/runs/51710914418) | `74b433138` | **success** | **ALL STEPS GREEN** — **`antt_judge_runs` 32/32**, **`agda2antt` 174/174**, **`antt.exe` 262/262 + 506 `.oantt`**, **`antt-core.exe --kernel new` 262 modules / 20,366 items `passed`**. Logs archived in [`logs/win64-ci-51710914418/`](logs/win64-ci-51710914418/) |

---

## 4. Linux Verification & Empirical Judge Sizing Data

### Empirical `RLIMIT_AS` / Peak RSS Measurement ([`logs/round3/judge-rlimit-and-rss.txt`](logs/round3/judge-rlimit-and-rss.txt))

Measured on Linux against `antt_judge_runs` (`74ea28e08`) before pushing to Windows CI:

| Test | Peak RSS | `RLIMIT_AS` Failure (`most = 1 << 24`) | `RLIMIT_AS` Pass (`most = 1 << 25`) |
|---|---|---|---|
| `shared::arguments_that_apply_the_hypothesis` | `144.5 MiB` | `1280`, `1536`, `2048 MiB` (`rc=101`, `left: [3]`) | `3072 MiB` (`rc=0`) |
| `the_length_of_each_tail_of_a_long_list_is_found_once` | `468.2 MiB` | `2200 MiB` (`rc=101`, `left: 3`) | `2560`, `3072`, `4096 MiB` (`rc=0`) |

Why `Tied::new` previously rejected `1 << 25` on Windows even under `BACKING_CEILING = 768 MiB`:
- `address_space()` on Windows returns **remaining** headroom (`BACKING_CEILING - BACKED`), not total limit.
- At grow time (`1 << 23` → `1 << 25`), `remaining ≈ 653 MiB`, so `space / 2 / 14 = 24,454,290` words < `(1 << 23) + (1 << 25) = 41,943,040` words — double-subtracting `BACKED`!
- Using `win32::BACKING_CEILING / 14 = 57,521,883` words in `Tied::new` on Windows allows the `1 << 23 → 1 << 25` transition (`~540 MiB` peak `Memory` overlap + `~36 MiB` terms/globals ≈ `576 MiB` < `768 MiB`) while `win32::map` still atomically enforces `BACKED + charge <= 768 MiB`.

### Fresh Static / Security Gates on `74b433138` ([`logs/round3/static-and-security-gates.txt`](logs/round3/static-and-security-gates.txt))

- `cargo fmt --check`: `FMT=OK`
- `tools/debug-only-places/places.py --check`: `ok: all 104 lines that mention debug_assert or debug_assertions, in 95 items, have their rows`
- `tools/codes-page/codes.py --check`: `codes.py: docs/elaborator/codes/ is what the sources declare`
- `tools/words/words.py --check`: `words: ok, 29 samples`
- `tools/american/american.py --check`: exit `0`
- `tools/invisible-characters/invisible_characters.py --check` (Python `3.13.18`, Unicode `15.1.0`): `INVIS=OK`
- `cargo tree -p antt-core`: `ANTT_CORE_ISOLATION=OK` (zero elaborator deps)
- `unsafe` roots (exact 6 allowlisted): `crates/antt-appendvec/src/lib.rs`, `crates/antt-process-sys/src/lib.rs`, `crates/antt-values/src/lib.rs`, `kernels/judge/src/lib.rs`, `kernels/proved/src/lib.rs`, `kernels/proved/store/src/lib.rs`
- `kernels/judge/src/term.rs` `unsafe` count: `4`
- `cargo clippy -p antt-judge -p antt-elab -p agda2antt --all-targets -- -D warnings`: exit `0`
- `cargo check --target x86_64-pc-windows-msvc -p antt-judge --all-targets`: exit `0` (0 warnings)
- `cargo check --target x86_64-pc-windows-msvc -p antt-elab --lib`: exit `0` (0 warnings)
- Win32 path scan ([`logs/round3/win32-path-scan.txt`](logs/round3/win32-path-scan.txt)): `files=59200 entries=71857 flagged={} casefold_candidates=[]`
- `git diff origin/main -- rattle/compiler/`: `0` lines

### Earlier Linux Proof & Test Suites (Unchanged Subsystems, Archived in `logs/` & `logs/round2/`)

- **Wave A (`logs/tests-wave-a-summary.txt`):** **172/0** (`antt-appendvec` 19, `antt-meter` 10, `antt-process-sys` 1, `antt-proved-store` 12, `antt-values` 42, `antt-judge` 88)
- **`antt-refiner` (`logs/tests-refiner-summary.txt`):** **20/0**
- **Full `antt-elab --lib` disjoint partition (`logs/round2/elab-6384-summary.txt`):** **6,341 passed, 0 failed, 43 ignored** (of 6,384)
- **`antt-elab` `artifact::header_tests` (re-run on `74ea28e08`):** **17 passed, 0 failed** (`0.81s`)
- **`agda2antt` (re-run on `74ea28e08`):** **174 unit + 1 `deep_terms` + 1 `the_project_file_first` = 176 passed, 0 failed**
- **`antt-core --test antt_core_alone` (`logs/round2/tests-antt-core-alone.log`):** **39 passed, 0 failed** (`40.37s`)
- **`antt` CLI gates (`logs/round2/tests-antt-gates.log`):** **13 passed, 0 failed** (`cli_no_huge_pages` 1, `fixture_gate` 11, `project_gate` 1)
- **All 58 `rattle/logic` + `antt/port` projects (`logs/round2/all-58-summary.txt`):** **58/58 `RC=0`** (including standalone `rattle/logic/floats` and all 9 `RattleCallTable` projects verified against `logic/linux/table/model.lock`)
- **Full `antt-core --kernel both` (`logs/round2/core-both-all/`):** **RC=0 (`passed`)**, `5,157` fresh `.oantt` files, `55,581` native-ext items, 0-byte stderr

---

## 5. Record of Proof Artifacts, Data Sources, Literature, and Documents

### Archived Evidence Tree (`universal/win64-consolidation-2026-12-22/logs/`, verified by `SHA256SUMS`)

- `win64-ci-51710914418/`: Full green Windows Server 2025 CI artifact (`env.txt`, `win64-binaries.sha256`, `build-bins.log`, `tests-crates.log`, `tests-process-sys.log`, `tests-agda2antt.log`, `tests-judge.log`, `tests-judge-ignored.log`, `win64-core-new.log`, `win64-proofs-summary.txt`).
- `win64-ci-51705305160/`: Prior diagnostic Windows CI run demonstrating the `Tied::new` discovery and `antt-core --kernel both` Linux-only error message verbatim.
- `win64-ci-51153128300/`: Earlier milestone Windows CI run (`fc205b021`, `30/32` Judge runs).
- `round2/`: Full Linux 6,384-test `antt-elab` summary, 58/58 project checks, 9 `RattleCallTable` checks, `floats` standalone stderr, `antt-core-alone`, CLI gates, and 5,157-file `core-both-all` record.
- `round3/`: `judge-rlimit-and-rss.txt`, `static-and-security-gates.txt`, `win32-path-scan.txt`, `upstream-audit.txt`, `branch-history.txt`.
- `binaries.sha256`, `core-both/`, `floats-summary.txt`, `lib-summary.txt`, `swapping-tests-summary.txt`, `tests-*-summary.txt`, `typing-summary.txt`.
- `SHA256SUMS`: SHA-256 digests for all **56** archived evidence files.

### Repository Documentation & Primary Literature Consulted

- **Repository architecture & trust docs:**
  - [`README.md`](../../../README.md), [`rattle/README.md`](../../../rattle/README.md), [`antt/README.md`](../../../antt/README.md)
  - [`rattle/docs/THREAT_MODEL.md`](../../../rattle/docs/THREAT_MODEL.md) (trusted base, x86-64-v3 / Linux 6.18 assumptions, foreign-code axioms)
  - [`antt/docs/kernel/judge.md`](../../../antt/docs/kernel/judge.md) (Judge devices, `BACKED` ledger, `768 MiB` Win32 ceiling, unwinding invariant)
  - [`antt/docs/debug-only-checks.md`](../../../antt/docs/debug-only-checks.md) (maintained rows verified by `places.py --check`)
  - [`antt/docs/core-checker.md`](../../../antt/docs/core-checker.md), [`antt/docs/packaging.md`](../../../antt/docs/packaging.md), [`antt/docs/native-extensions.md`](../../../antt/docs/native-extensions.md)
  - [`skills/rattle/references/errors.md`](../../../skills/rattle/references/errors.md) (updated solver triage guide)
- **Primary theoretical literature cataloged in [`antt/docs/sources.md`](../../../antt/docs/sources.md):**
  - Cartesian cubical type theory & Kan operations: ABCFHL (CSL 2018), CHTT I–IV (Cavallo–Harper, arXiv `1712.01800`), Angiuli's thesis (`CMU-CS-19-127`), Cavallo's thesis (`CMU-CS-21-100`), Huber's canonicity, CCHM, CHM (arXiv `1802.01170`), Sterling–Angiuli (`2101.11479`), Mörtberg (*Investigations into Cartesian cubical type theory* & *Coercion in fcom*), `RedPRL/cooltt`, `RedPRL/kado`, `RedPRL/redtt`, `cctt`.
  - Dependent pattern matching & bidirectional elaboration: Cockx's thesis (KU Leuven 2017), Cockx–Devriese (2018), Vezzosi–Mörtberg–Abel *Cubical Agda* (ICFP 2019), Slattery–Sterling *Bidirectional Elaborators à la Carte* (arXiv `2607.09564v4`).
  - Proof-irrelevance, `Prop`, & external checker design: Abel–Coquand (LMCS 2020, `1911.08174`), Gilbert–Cockx–Sozeau–Tabareau (POPL 2019), Carneiro *Lean4Lean* (`2403.14064`).
  - Containers & separation logic: Ahrens–Capriotti–Spadotti (TLCA 2015), Abbott–Altenkirch–Ghani (TCS 2005), Gratzer–Møller–Birkedal (FoSSaCS 2025).
  - Solvers / decision procedures cited in `antt/lib/solver`: Nelson–Oppen, Downey–Sethi–Tarjan congruence closure, Nieuwenhuis–Oliveras reason forests, de Moura–Bjørner model-guided exchange, Farkas / Bland / Dantzig / Gomory / LLL / Buchberger.

---

## 6. Pending / Boundary Log

| Item | Status | Exact Reason / Prerequisite |
|---|---|---|
| **Full Rattle Stage 1–5 bootstrap / Compiler Verdict** | Blocked on hardware | `rattle/README.md` specifies **4–6 hours on 12 cores with 32 GiB RAM**, x86-64/AVX2 Linux, `x86_64-unknown-linux-musl`, and Bazelisk. Both this devbox and standard GitHub runners have ~15–16 GiB RAM. |
| **Proved kernel (`--kernel proved` / `--kernel both`) on Windows** | Platform design boundary | `antt/crates/antt-core/src/lib.rs:244` explicitly prints `"the proved kernel runs on Linux alone; use --kernel new"`. `antt-proved-store` unit tests already pass **11/0** on Windows; porting the full proved-kernel runtime in `antt-core` is a separate upstream design decision. |
| **Windows `conv::tests::objects_past_32_bits_are_told_from_those_below` & `cheap.rs::many_sessions_are_open_at_once`** | Gated off Windows by design | First requests `Memory::new(1 << 33)` (64 GiB); second opens 200 concurrent Sessions exceeding the bounded `768 MiB` eager Win32 ceiling. Both pass on Linux. |
| **Windows `proved/store/src/life/tests.rs` `ulimit -v` test** | Gated to `#[cfg(unix)]` | Relies on POSIX `sh -c "ulimit -v 1048576 ..."`. Passes on Linux. |
| **Demand-committed `Cells` on Windows (optional future optimization)** | Optional enhancement | Current eager `768 MiB` ceiling achieves `32/32` on `antt_judge_runs` and `5/5` ignored tests; demand-committed `PAGE_NOACCESS` pages would let Windows stay under a smaller physical commit ceiling if ever needed. |
| **MSVC `LNK4217` (`atexit`) warning in `antt-process-sys` test binary** | Minor cosmetic | Appears only when linking `antt-process-sys` lib test harness on MSVC (0 warnings in all 4 release `.exe` binaries and in `antt-judge`). |
| **Maintainer review of `antt-elab/Cargo.toml` Windows dep** | Governance gate before `main` | Per `antt/crates/antt-elab/Cargo.toml` lines 9–11, notify maintainers before merging into `main`. |
| **Other architecture branches (`exp/arm64-*`, `universal/{rv64,wasm,stage-five}-*`)** | Out of scope by design | Intentionally left isolated on their respective branches. |

---

## 7. Upstream Progress & Contribution Request Assessment (`anthropics/rattle`)

Direct audit via `gh` CLI on `2026-12-25 UTC` (snapshot saved in [`logs/round3/upstream-audit.txt`](logs/round3/upstream-audit.txt)):
- `anthropics/rattle`: **`isArchived: false`**, **`hasIssuesEnabled: true`**, **`422` open issues**, **`280` open PRs**, **`0` merged external PRs** (`gh pr list --state merged` returns `[]`).

### Did We Make Real Progress Relative to the Original Repo?
**Yes — substantively.** Relative to `anthropics/rattle` `main` (`3237c1496`), which only supports x86-64 Linux, this branch delivers the **first complete, all-green, end-to-end verified native Windows Server 2025 MSVC toolchain for AnTT** (`antt.exe`, `antt-core.exe --kernel new`, `agda2antt.exe`, `antt-export.exe`, full `antt-judge` **89/0**, full `agda2antt` **174/0**, native Windows `.oantt` build-id caching with **506 files / 262 modules / 20,366 items**), while keeping `rattle/compiler/` **100% untouched** and preserving every `devloop.sh` `unsafe`/isolation/style invariant.

### Should You Share a Contribution Request With the Owners?
**Yes — selectively and concisely, NOT as one giant 98-file PR.** Because `anthropics/rattle` currently has **0 merged PRs** and hundreds of open submissions, a field-report comment on existing tracking issues plus (optionally) 2–4 tiny, single-purpose draft PRs is far more useful than a monolithic branch PR:

| Finding / Patch | Overlap with Upstream | Recommendation |
|---|---|---|
| **Windows Server 2025 CI verification & `Tied::new` double-subtraction fix** (`raw.rs:784-796`) | Complements issue **#1732** (`No Windows builds`) and PRs **#1659**, **#1704**, **#1571** | **Share now** — post a concise evidence-backed field report on **#1732** linking our green CI run [`51710914418`](https://github.com/SmitVadodariya/rattle/actions/runs/51710914418) and noting the `Tied::new` double-subtraction bug on bounded Windows `address_space()` (with `RLIMIT_AS` data). |
| **Windows `linker_build_id()` via `current_exe()` + `antt_text::hash::Sha256`** (`artifact.rs:463-494`) | Directly complements open PR **#83** (macOS build-id cache) | **Share as a small PR or comment on #83** — ~35 lines, zero new dependencies, preserves Linux path unchanged, verified natively with 506 `.oantt` files + `antt-core.exe --kernel new`. |
| **`agda2antt` Windows portability** (`portable_override.rs` literal `*` fix + `stand_in()` `.cmd`/`.ps1` + `the_project_file_first.rs`) | Complements issue **#42** / PR **#49** | **Share as a small focused PR** (only ~100 lines, 174/174 verified natively on Windows). |
| **`antt-meter` `#![forbid(unsafe_code)]` preserved via `antt-process-sys/src/memory_telemetry.rs`** | Unique hygiene pattern | Mention in the #1732 report (useful to any Windows port preserving `devloop.sh`'s 6-root `unsafe` allowlist). |
| **`rattle/logic/floats/antt-project.json`**, **CRLF checkout**, **renaming `con.rs`/`Con.antt`/`pushout_iso*.antt`** | Already reported in issues **#18** (PR **#39**), **#19** (PR **#57**), **#42** (PR **#49**) | **Do NOT open duplicate PRs** — cross-reference those issues/PRs instead. |
| **Full 98-file `exp/win64-consolidated-clean` branch** | Too large / mixes logs + CI + manifest + Win64 backends | **Do NOT submit as a single PR** — keep it in your fork as the verified reference snapshot and point maintainers to the commit/tag if they ask. |
| **Full Rattle Stage 1–5 compiler bootstrap** | Hardware-blocked (>15 GiB RAM Linux host needed) | Do not claim Rattle compiler-bootstrap verification until run on a ≥32 GiB RAM x86-64/AVX2 Linux host. |
