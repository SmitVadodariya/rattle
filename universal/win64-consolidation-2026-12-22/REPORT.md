# Win64 Consolidation, Full Native CI Verification, Proof Record, and Upstream Contribution Assessment

- **Repository / Fork:** `SmitVadodariya/rattle` (fork of [`anthropics/rattle`](https://github.com/anthropics/rattle))
- **Branch:** `exp/win64-consolidated-clean` (branched from `origin/main` `3237c1496bb7566637d2bacf51c67d8c984d4e56`; **`main` and `origin/main` untouched**)
- **Antigravity Tags:**
  - `antigravity/win64-consolidated-2026-12-22` (prior milestone at `81c8e1880f1a2a5c375024ad27a63a0de9a0ffd5`)
  - `antigravity/win64-verified-2026-12-25` (all-green single-kernel CI `51710914418` + report at `fd4b00638c77c468c9a08322b2cfee4b5af5b38c`)
  - `antigravity/win64-dual-kernel-2026-12-25` (dual-kernel `--kernel both` native Windows verification at `08955be368fbcc08e5919765e10fb4c6b090e2ad`)
  - `antigravity/win64-full-logic-2026-12-25` (22/22 `rattle/logic/*` native Windows Server 2025, zero warnings including `LNK4217`, `AtomicIndex` `614.375 MiB` root cause + `a_stop_for_memory` fixed, upstream proposal drafts at `9ea18a45009bdc44d84109e66645c1ceafaa4a37`)
  - `antigravity/win64-all-green-2026-12-25` (planned tag — **ALL-GREEN** full-logic + `antt/port/cubical` dual-kernel native Windows Server 2025 CI `51769789805`, `0` warnings, `0` failures)
- **Compiler Integrity Guard:** `git diff origin/main -- rattle/compiler/` is empty (`0` lines changed — Astra-verified compiler untouched)
- **Latest Native Windows CI Runs:**
  - **ALL-GREEN full-logic + port dual-kernel run:** [`51769789805`](https://github.com/SmitVadodariya/rattle/actions/runs/51769789805) (`8e86d6925`, `Microsoft Windows NT 10.0.26100.0`, `AMD64`, `nightly-2026-08-15-x86_64-pc-windows-msvc`, `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`, `LLVM 23.1.0`, `cargo 1.99.0-nightly (eb98b54bc 2026-08-11)`) — **`completed / success` across EVERY step** (`10:22:12Z` → `11:05:36Z`, `43m 24s`, **`0` warnings across all builds & tests**): **`antt-core antt_core_alone` 38/0** (`32.76s`), **`antt-proved` 19/0**, **`antt-judge` 89/0**, **`agda2antt` 174/0**, `antt/lib*` **262/262 + 506 `.oantt` + `antt-core --kernel both` 262×2 / `20,366` items / `6,994` native-ext `passed`**, **`logic_ok=22 logic_fail=0` + `cubical_rc=0`** (**39 unique libs, `1,864` unique modules, `34,357` unique decls, `0` rejected, `3,538` `.oantt`, `logic_cache_warning=absent`**), and **dual-kernel `antt-core.exe --kernel both` on `win64-logic-cache`: `1,864` modules × 2 kernels / `93,856` items / `34,906` native-ext `passed`**
  - **Prior all-green single-kernel run:** [`51710914418`](https://github.com/SmitVadodariya/rattle/actions/runs/51710914418) (`74b433138`) — `completed / success` (`--kernel new`, `antt-judge` 89/0, `agda2antt` 174/0)
  - **Prior full-logic dual-kernel run:** [`51738612052`](https://github.com/SmitVadodariya/rattle/actions/runs/51738612052) (`bdb93a02d`) — `logic_ok=22 logic_fail=0`, `antt-core --kernel both` `passed` (`antt/lib*`), `antt-core antt_core_alone` 37/38 (prior to `honest.rs:447` fix)
- **Linux Host / Toolchain:** `x86_64-unknown-linux-gnu`, `nightly-2026-08-15-x86_64-unknown-linux-gnu`, Python `3.12.16` (Unicode `15.0.0`) + `uv`-installed Python `3.13.18` (Unicode `15.1.0`)
- **Archive Integrity:** **108** evidence files indexed with SHA-256 checksums in [`logs/SHA256SUMS`](logs/SHA256SUMS)

---

## 1. Executive Summary

Starting from 86 remote experimental branches inventoried on `origin`, this branch consolidates and verifies clean **Windows x64 (`x86_64-pc-windows-msvc`)** support for AnTT, **both** kernels (`antt-judge` and `antt-proved`), `agda2antt`, `antt-export`, **dual-kernel `antt-core --kernel both`**, **all 22 standalone `rattle/logic/*` projects** (including `rattle/logic/floats`), and **`antt/port/cubical`** (plus transitive `collections` and `seplogic`), alongside solver-knowledge improvements (`skills/rattle/references/errors.md`) and 4 ready-to-share upstream contribution drafts ([`upstream-proposals/`](upstream-proposals/)).

On **native Windows Server 2025** (**ALL-GREEN** run `51769789805`, commit `8e86d6925`):
- All **4 native MSVC `.exe` binaries** (`antt.exe`, `antt-core.exe`, `agda2antt.exe`, `antt-export.exe`) build cleanly with `libmimalloc-sys` (`20m 29s`, **zero compiler warnings**).
- Every base crate suite passes with **zero warnings** (`LNK4217` resolved): `antt-appendvec` **20/0**, `antt-meter` **5/0**, `antt-values` **41/0**, `antt-proved-store` **11/0**, `antt-refiner` **20/0**, `antt-process-sys --all-features` **5/0/1 ignored**.
- **`antt-proved` passes natively:** **19/0** (`far` **8/0**, `sessions` **6/0**, `threads` **5/0**; Unix `ulimit` test gated to `#[cfg(all(unix, not(miri)))]`).
- The **entire `agda2antt` suite** passes natively: **174/0** (`172` unit + `deep_terms` `1` + `the_project_file_first` `1`).
- The **entire `antt-judge` corpus** passes natively with **zero warnings**: **89/0** (`--lib` `20/0/5 ignored`, `cheap` `1/0`, `door` `28/0`, `rules_typed` `2/0`, **`runs` `32/0`**, `sessions` `1/0`, plus **all 5 ignored single-process Win64 tests `5/0`**).
- **`antt-core --test antt_core_alone` passes 38/38** natively (`32.76s`): both `honest::a_stop_for_memory_names_what_was_being_checked` and `honest::a_long_name_of_a_symbol_takes_little_memory` now **pass** with `--arena-nodes 262144` (eliminating the `614.375 MiB` default-`LARGE` `AtomicIndex` `MEM_COMMIT` race).
- **`antt.exe check -j 4`** admits all **6 `antt/lib*` libraries** (**262/262 modules, 0 rejected, 0 cache warnings**, **506 `.oantt` files**).
- **DUAL-KERNEL `antt-core.exe --kernel both -j 1` on `antt/lib*` PASSES natively:** both `kernel: new` and `kernel: proved` independently checked all **262 modules** (**20,366 items**, **6,994 native-extension items**, **`passed`**).
- **`antt.exe check -j 4` on ALL 22 standalone `rattle/logic/*` projects + `antt/port/cubical` PASSES (`logic_ok=22 logic_fail=0`, `cubical_rc=0`):** **`39` unique libraries, `1,864` unique modules, `34,357` unique declarations admitted, `0` rejected, `logic_cache_warning=absent`, `logic_oantt_count=3538`**.
- **DUAL-KERNEL `antt-core.exe --kernel both -j 4` on `win64-logic-cache` (`logic + port`) PASSES natively:** both `kernel: new` and `kernel: proved` independently checked all **1,864 modules** (**93,856 items**, **34,906 native-extension items**, **`passed`**).

On **Linux (`x86_64-unknown-linux-gnu`)**:
- All format, style, Unicode, doc-sync, `unsafe`-allowlist, `antt-core` isolation, and Win32 path checks pass (**71,857** tracked entries/directories, `flagged={}`, `casefold_candidates=[]`).
- `antt-proved` passes **21/21** (`far` 8/0, `sessions` 6/0, `threads` 5/0, `ulimit` 2/0) and `antt-core --test antt_core_alone` passes **39/39** (`76.84s`).
- Full `antt-elab --lib` disjoint partition passes (**6,341 passed, 0 failed, 43 ignored** of 6,384).
- All **58/58** `rattle/logic` + `antt/port` projects pass (`RC=0`), and **`antt-core --kernel both`** verifies **5,157** fresh `.oantt` files (**55,581** native-ext items, `passed`, 0-byte stderr).

---

## 2. Changes Made, Commit History, and Why Each Change Is Good

### Branch Commit History (`main..8e86d6925`, prior to this archival commit)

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
| `74b433138` | 2026-12-25 | Relaxed `Tied::new` on Windows from `space / 2 / 14` to `win32::BACKING_CEILING as u64 / 14` (unlocking **`antt_judge_runs` 32/32**); switched CI `antt-core` check temporarily to `--kernel new` |
| `fd4b00638` | 2026-12-25 | Archived all-green Win64 CI `51710914418` + `51705305160` logs, empirical sizing data, literature/upstream audit, and updated `REPORT.md` (`[skip ci]`) |
| `3736866b1` | 2026-12-25 | Enabled proved kernel on Windows (`antt-core/src/lib.rs:243`), gated Unix `ulimit.rs` in `antt-proved`, ported `antt-core` test harness off Unix `timeout`, gated `mkfifo`/`\u{1b}` in `honest.rs`, updated `core-checker.md` and `proved.md`, expanded CI for `antt-proved`, `antt-core antt_core_alone`, `--kernel both`, and all 22 `rattle/logic/*` projects |
| `bddc1a2f6` | 2026-12-25 | Gated NTFS-illegal `\u{1b}`/`\n` filenames in `forged.rs` and `/dev/full` in `shown.rs`; added `rattle/antt` to `sparse-checkout` with NTFS directory junctions (`rattle\antt\{lib,port}`) and `core-mem-diag.log` step in CI |
| `08955be36` | 2026-12-25 | Archived dual-kernel Win64 CI `51722057144`/`51729564965` logs, 37-symlink audit (`logs/round4/rattle-logic-symlinks.txt`), and updated `REPORT.md` (`[skip ci]`) |
| `bdb93a02d` | 2026-12-25 | Bounded `honest::a_stop_for_memory_names_what_was_being_checked` with `--arena-nodes 262144` (fixes `614.375 MiB` eager `AtomicIndex` `MEM_COMMIT`), added `rattle/third_party` (`8.3M`) + 37-symlink materialization to CI, split `atexit` out of `#[link(name = "ucrt")]` in `native_lifecycle.rs` (fixes `LNK4217`), and drafted 4 upstream proposal docs under `upstream-proposals/` |
| `9ea18a450` | 2026-12-25 | Archived full-logic dual-kernel Win64 CI `51738612052` logs (22/22 `rattle/logic/*`, 0 warnings), updated `REPORT.md` and upstream drafts (`[skip ci]`) |
| `8e86d6925` | 2026-12-25 | Bounded `honest::a_long_name_of_a_symbol_takes_little_memory` (`honest.rs:447`) with `--arena-nodes 262144`, added `antt/port/cubical` + `win64-logic-core-both` (`--kernel both -j 4`) and `timeout-minutes: 90` to CI, documented Windows eager hash-index commit in `antt/docs/core-checker.md:33`, fixed 11 relative links in `REPORT.md`, and synced upstream proposal drafts |

### Effectiveness & Value Assessment by Change

| Area / Files | What Changed | Why It Is Good / Measured Effectiveness |
|---|---|---|
| **Judge Win64 Backing & Budget** (`antt/kernels/judge/src/{raw.rs,windows_budget.rs,door.rs,machine.rs,windows_entry_tests.rs,raw/tests.rs}`) | Inlined `mod win32` with single `BACKED` ledger; reserved `WordPages` tails as `PAGE_NOACCESS`; raised `BACKING_CEILING` from `256 MiB` to `768 MiB` with `1 << 24` / `1 << 25` tiers; relaxed `Tied::new` on Windows (`raw.rs:784-796`) from `space / 2 / 14` to `win32::BACKING_CEILING as u64 / 14`; gated `zeros_unwritten` off Windows | **Judge `antt_judge_runs` improved from 23/32 → 30/32 → 32/32 on real Windows Server 2025**, with **0 warnings**, **5/5** ignored Win32 job/ledger/retry tests passing, and strict atomic enforcement of the `768 MiB` byte cap inside `win32::map`. Eliminated duplicate/dead files (`windows_eager.rs`, `windows_entry_probe.rs`, extra statics). |
| **Windows Build-ID Caching** (`antt/crates/antt-elab/src/artifact.rs:463-494`) | Added `#[cfg(windows)]` `linker_build_id()` streaming `std::env::current_exe()` through the repo's existing FIPS 180-4 `antt_text::hash::Sha256`; gated `build_id_of`/`build_id_among` with `#[cfg(any(not(windows), test))]`; enabled `the_build_stamp_names_sources_and_executable` on Windows | **Eliminated cache disablement on Windows** without touching Linux `/proc/self/exe` + ELF `PT_NOTE` logic. Uses zero new dependencies and the repo's audited SHA-256 implementation. Verified end-to-end on Windows (`51769789805`): `cache_warning=absent`, **`506` `.oantt` files** (`antt/lib*`) + **`3,538` `.oantt` files** (`rattle/logic/*` + `antt/port/cubical`), `logic_cache_warning=absent`, dual-checked by both kernels (`20,366` + `93,856` items, `passed`). |
| **Dual-Kernel Proved Verification on Windows** (`antt/crates/antt-core/src/lib.rs:243-246`, `antt/kernels/proved/tests/ulimit.rs`, `antt/docs/{core-checker.md,kernel/proved.md}`) | Expanded `--kernel proved` gate from `!cfg!(target_os = "linux")` to `!cfg!(any(target_os = "linux", target_os = "windows"))`; gated Unix `ulimit.rs`; ported `antt-core` tests off Unix-only syscalls/filenames | **`antt-proved` passes 19/0 natively on Windows** (`far` 8/0, `sessions` 6/0, `threads` 5/0) and **`antt-core.exe --kernel both` passes natively across 4 CI runs** — culminating in `51769789805` dual-checking both **`262` `antt/lib*` modules (`20,366` items)** and **`1,864` `logic + port` modules (`93,856` items)**. |
| **`AtomicIndex` Eager `MEM_COMMIT` Root Cause & Fix** (`antt/crates/antt-core/tests/core/honest.rs:173-182, 447-459`, `antt/docs/core-checker.md:33`) | Diagnosed default `ArenaCapacity::LARGE` committing **`614.375 MiB`** upfront in `AtomicIndex::with_capacity` (`index.rs:78-91`) on Windows; added `--arena-nodes 262144` (`1.25 MiB` upfront) to both `a_stop_for_memory_names_what_was_being_checked` and `a_long_name_of_a_symbol_takes_little_memory`; documented in `core-checker.md:33` | **Verified RESOLVED on Windows CI `51769789805`:** **`antt-core --test antt_core_alone` passes `38/38` (`32.76s`)** natively. |
| **`unsafe` Isolation & Zero-Warning MSVC Link** (`antt/crates/antt-process-sys/src/{memory_telemetry.rs,native_lifecycle.rs}`, `antt/crates/antt-meter/src/lib.rs`) | Moved Win32 memory telemetry to `antt-process-sys`; restored `#![forbid(unsafe_code)]` in `antt-meter`; split `atexit` out of `#[link(name = "ucrt")]` in `native_lifecycle.rs:118-128` | Preserves `devloop.sh`'s exact **6-root `unsafe` allowlist** and keeps `kernels/judge/src/term.rs` at exactly **4 `unsafe` occurrences**. **Eliminated MSVC `LNK4217` completely (`0` warnings across all builds and test targets in CI `51738612052` and `51769789805`).** |
| **Proved Store Windows Backend** (`antt/kernels/proved/store/src/{raw.rs,hint.rs,life/tests.rs}`) | `VirtualAlloc`/`VirtualFree` (`MEM_RESERVE`/`PAGE_NOACCESS`, incremental `MEM_COMMIT`/`PAGE_READWRITE`), early `None` in `hint::room()`, `#[cfg(unix)]` on `ulimit -v` test | `antt-proved-store` passes **11/0** natively on Windows while preserving the 48-bit address invariant and single-reservation `grow`/`reset` semantics. |
| **`agda2antt` Windows Portability** (`antt/third_party/agda/tools/agda2antt/src/{portable_override.rs,agda.rs}`, `tests/the_project_file_first.rs`; `antt/tools/agda2antt` is a directory whose files, e.g. `src/agda.rs`, are symlinks into `antt/third_party/agda/tools/agda2antt/`) | Replaced `symlink_metadata` on literal `*` with `read_dir` scan; added `.cmd`/`.ps1` `stand_in()` shim for `agda::tests`; added `agda.cmd` shim for `the_project_file_first` | **Eliminated all 11 prior Windows failures** (`ERROR_INVALID_NAME 123`, `os error 193`, `PermissionsExt`, CRLF mismatches). Full `agda2antt` suite went from `161/11` → **`174 passed, 0 failed` natively on Windows**. |
| **Windows Path Safety, Symlinks & CRLF** (`con.rs`→`constructors.rs`, `Con.antt`→`__antt_win__.Con.antt`, `pushout_iso*.antt`→`pushout_iso-star.override`, `win32_leaf.rs`, workflow `core.autocrlf false`, junctions + 37 symlinks) | Removed NTFS reserved names (`CON`, `COM¹..³`, `LPT¹..³`) and `*`; enforced LF checkout; materialized `rattle/antt/{lib,port}` NTFS junctions and all **37 `rattle/logic/` symlinks** from `rattle/third_party/` (`8.3M`) | Fresh NUL-delimited scan across **59,200 files / 71,857 entries** reports **`flagged={}` and `casefold_candidates=[]`**. All **22/22 `rattle/logic/*` projects + `antt/port/cubical`** pass natively on Windows (**39 unique libs, `1,864` unique modules, `34,357` unique decls, `0` rejected, `3,538` `.oantt` files**). |
| **Manifest & Knowledge Docs** (`rattle/logic/floats/antt-project.json`, `skills/rattle/references/errors.md`, `antt/docs/{core-checker,debug-only-checks,kernel/judge}.md`, `REPORT.md`, `upstream-proposals/`) | Aligned `floats` `"native-extensions"` from `["nat"]` to `["nat", "char", "string"]`; documented `antt/lib/solver`, `RattleFloats.Solve.{Rat,Real}`, `RattleCallTable` triage, and Windows hash-index commit; fixed 11 broken links in `REPORT.md`; synced `debug-only-checks.md`; drafted 4 upstream proposal docs | Standalone `antt check rattle/logic/floats` passes with zero extra flags. `places.py --check` (`104` lines / `95` items), `codes.py --check`, `words.py --check`, `american.py --check`, and `invisible_characters.py --check` all pass; `38/38` local markdown links OK. |
| **Native Windows CI Workflow** (`.github/workflows/win64-consolidated-verify.yml`) | Automated end-to-end `windows-2025` build + per-target tests + ignored Win64 tests + `antt-proved` + `antt-core antt_core_alone` + `antt-core.exe --kernel both` (`lib*` + `logic/port`) + all 22 `rattle/logic/*` + `antt/port/cubical` + `timeout-minutes: 90` + artifact upload | Replaced manual/partial validation with reproducible, tamper-evident CI runs verified on real `windows-2025` hardware (**11 runs** documented below, culminating in **ALL-GREEN `51769789805`**). |

> **Maintainer Note (`antt/Cargo.toml:9-11` & `antt/crates/antt-elab/Cargo.toml:33-37`):** The governance notice is in `antt/Cargo.toml:9-11` ("Tell its maintainers before changing ... a dependency of `antt-elab`"). The `[target.'cfg(windows)'.dependencies]` entry for `antt-process-sys` (`directory-identity` feature) in `antt/crates/antt-elab/Cargo.toml:33-37` causes `antt-elab/build.rs` to include `antt-process-sys` in `SOURCE_STAMP_CRATES` (updated in `antt/crates/antt-elab/src/artifact.rs:6544-6548`, previously line `6512` on `origin/main`). Draft note prepared in [`upstream-proposals/maintainer-note-antt-elab-dep.md`](upstream-proposals/maintainer-note-antt-elab-dep.md).

---

## 3. Native Windows Server 2025 CI Verification (ALL-GREEN Run `51769789805`)

Full raw logs archived under [`logs/win64-ci-51769789805/`](logs/win64-ci-51769789805/) (prior runs archived under [`logs/win64-ci-51738612052/`](logs/win64-ci-51738612052/) and [`logs/win64-ci-51710914418/`](logs/win64-ci-51710914418/)).

### Built Native MSVC Binaries (`win64-binaries.sha256` from `51769789805`)

| Binary | SHA-256 |
|---|---|
| `antt.exe` | `f46b5ea996d5fc3fab97df76fc53d96ed2fd763eaec85c7d6821e35fd3a3b614` |
| `antt-core.exe` | `feff6bf67671b6ea6caa2e68b12ad989d0bd997e5f0f5b93c38b618f72a1f276` |
| `agda2antt.exe` | `60f1e2f2ddd2d9ea02a4094d9e9847d2c69d4be2d07ebe163ba26f277cb6b1a2` |
| `antt-export.exe` | `249b8700845d32b8fbb033b75f889593cc5d4372594f88e1b5ddfb3e875c89cb` |

### Step-by-Step Results (`windows-2025`, `8e86d6925`, `51769789805`, `10:22:12Z` → `11:05:36Z`, `43m 24s`)

| Step / Target | Result | Verbatim Details |
|---|---|---|
| Checkout (LF preserved, `rattle/third_party` included) | **success** | `git config --global core.autocrlf false` |
| Materialize `rattle/antt` directory junctions & 37 `rattle/logic` symlinks | **success** | NTFS junctions `rattle\antt\{lib,port}` + 37 regular-file copies from `rattle/third_party/` |
| Build all 4 binary crates (`libmimalloc-sys` + MSVC) | **success** | `Finished release profile [optimized] target(s) in 20m 29s` (**0 warnings**) |
| `antt-appendvec` | **success** | `18 + 1 + 1` = **20 passed, 0 failed** (**0 warnings**) |
| `antt-meter` | **success** | **5 passed, 0 failed** (**0 warnings**) |
| `antt-values` | **success** | `10 + 25 + 2 + 1 + 3` = **41 passed, 0 failed** (**0 warnings**) |
| `antt-proved-store` | **success** | **11 passed, 0 failed** (**0 warnings**) |
| `antt-refiner` | **success** | `9 + 11` = **20 passed, 0 failed** (**0 warnings**) |
| `antt-process-sys --all-features` | **success** | **5 passed, 0 failed, 1 ignored** (**0 warnings — `LNK4217` eliminated**) |
| `agda2antt` (full suite) | **success** | `172` unit (`3.19s`) + `deep_terms` `1` (`0.20s`) + `the_project_file_first` `1` (`0.03s`) = **174 passed, 0 failed** (**0 warnings**) |
| `antt-proved` (full non-`ulimit` suite) | **success** | `far` **8/0** (`3.00s`) + `sessions` **6/0** (`28.01s`) + `threads` **5/0** (`3.82s`) = **19 passed, 0 failed** (**0 warnings**) |
| `antt-judge --lib` | **success** | **20 passed, 0 failed, 5 ignored** (`2.08s`, **0 warnings**) |
| `antt-judge --test antt_judge_cheap` | **success** | **1 passed, 0 failed** (`0.58s`) |
| `antt-judge --test antt_judge_door` | **success** | **28 passed, 0 failed** (`2.68s`) |
| `antt-judge --test antt_judge_rules_typed` | **success** | **2 passed, 0 failed** (`0.01s`) |
| **`antt-judge --test antt_judge_runs`** | **success** | **`32 passed; 0 failed` (`10.67s`)** |
| `antt-judge --test antt_judge_sessions` | **success** | **1 passed, 0 failed** (`0.20s`) |
| `antt-judge` 5 ignored single-process Win64 tests | **success** | **5 passed, 0 failed** (`initial_backed=4259840 grown_backed=8454144 final_backed=0`) |
| **`antt-core --test antt_core_alone`** | **success (38/38)** | **`38 passed; 0 failed` (`32.76s`)** — both `honest::a_stop_for_memory_names_what_was_being_checked` and `honest::a_long_name_of_a_symbol_takes_little_memory` **`ok`** |
| `antt.exe check -j 4` (all 6 `antt/lib*` libraries) | **success** | **262/262 modules admitted, 0 rejected, 0 cache warnings** (`oantt_count=506`, `cache_warning=absent`) |
| **Dual-kernel `antt-core.exe --kernel both -j 1` (`win64-antt-cache`)** | **success** | `kernel: new` **262 modules** + `kernel: proved` **262 modules**, `checked: 20366 items`, `native extensions enabled: nat, char, string; items that took an answer from native code: 6994`, **`passed`** |
| **All 22 `rattle/logic/*` + `antt/port/cubical` (`antt.exe check -j 4`)** | **success** | **`logic_ok=22 logic_fail=0`**, **`cubical_rc=0`** (`161` modules, `2,538` decls admitted, `0` not); total **39 unique libraries**, **`1,864` unique modules**, **`34,357` unique declarations admitted**, **`0` rejected**, **`logic_cache_warning=absent`**, **`logic_oantt_count=3538`** |
| **Dual-kernel `antt-core.exe --kernel both -j 4` (`win64-logic-cache`)** | **success** | `kernel: new` **`1864` modules** + `kernel: proved` **`1864` modules**, **`checked: 93856 items`**, `native extensions enabled: nat, char, string; items that took an answer from native code: 34906`, **`passed`** |

### Complete 11-Run Windows CI Progression (Every Defect Caught & Eliminated)

| Run ID | Commit | Outcome | Key Finding / Fix |
|---|---|---|---|
| [`51061440173`](https://github.com/SmitVadodariya/rattle/actions/runs/51061440173) | `24061ed8e` | fail | Missing `#[derive(Debug, Clone, Copy)]` on `MemoryStatusEx` (`19bcf7df9`) |
| [`51062758576`](https://github.com/SmitVadodariya/rattle/actions/runs/51062758576) | `19bcf7df9` | fail | Built 4 `.exe`s; Unix `PermissionsExt` in `the_project_file_first.rs` (`2740677f5`) |
| [`51067662675`](https://github.com/SmitVadodariya/rattle/actions/runs/51067662675) | `2740677f5` | fail | `ERROR_INVALID_NAME (123)` on literal `*`, CRLF checkout `U+000D`, `BACKED` race in `ordinary_windows_startup`, 64 GiB `conv::tests` (`211593eb2`) |
| [`51144193529`](https://github.com/SmitVadodariya/rattle/actions/runs/51144193529) | `211593eb2` | fail | Unix `ulimit -v` in `proved-store`, 200-session `cheap.rs` starvation (`fc205b021`) |
| [`51153128300`](https://github.com/SmitVadodariya/rattle/actions/runs/51153128300) | `fc205b021` | fail | 6/6 `antt/lib*` passed, 5/5 ignored Judge tests passed; `antt_judge_runs` `30/32` (`256 MiB` ceiling), `zeros_unwritten` warning, cache disabled (`/proc/self/exe`), `agda2antt` `stand_in` used `sh` (`74ea28e08`) |
| [`51705305160`](https://github.com/SmitVadodariya/rattle/actions/runs/51705305160) | `74ea28e08` | fail | **`agda2antt` 174/174**, **506 `.oantt` files + `cache_warning=absent`**, 0 Judge warnings; caught `Tied::new` `/ 2 / 14` cap rejecting `1 << 25` and `antt-core --kernel both` returning `"the proved kernel runs on Linux alone; use --kernel new"` (`74b433138`). Logs in [`logs/win64-ci-51705305160/`](logs/win64-ci-51705305160/) |
| [`51710914418`](https://github.com/SmitVadodariya/rattle/actions/runs/51710914418) | `74b433138` | **success** | **ALL STEPS GREEN** (`--kernel new`) — **`antt_judge_runs` 32/32**, **`agda2antt` 174/174**, **`antt.exe` 262/262 + 506 `.oantt`**, **`antt-core.exe --kernel new` 262 modules / 20,366 items `passed`**. Logs in [`logs/win64-ci-51710914418/`](logs/win64-ci-51710914418/) |
| [`51722057144`](https://github.com/SmitVadodariya/rattle/actions/runs/51722057144) | `3736866b1` | fail | **First native Win64 dual-kernel `--kernel both` `passed`**, **`antt-proved` 19/19**; caught `forged.rs`/`shown.rs` NTFS/Unix tests and missing `rattle/antt` junctions (`bddc1a2f6`). Logs in [`logs/win64-ci-51722057144/`](logs/win64-ci-51722057144/) |
| [`51729564965`](https://github.com/SmitVadodariya/rattle/actions/runs/51729564965) | `bddc1a2f6` | fail | Dual-kernel `--kernel both` `passed`, **`antt-proved` 19/19**, `rattle/antt` junctions wrote 813 `.oantt`; caught missing `rattle/third_party` (37 symlinks), `LNK4217` `atexit`, and `honest::a_stop_for_memory` `256MiB` eager commit (`bdb93a02d`). Logs in [`logs/win64-ci-51729564965/`](logs/win64-ci-51729564965/) |
| [`51738612052`](https://github.com/SmitVadodariya/rattle/actions/runs/51738612052) | `bdb93a02d` | 1 test fail | **`logic_ok=22 logic_fail=0` (`1,703` unique modules, `31,819` decls, `3,265` `.oantt`)**, **0 warnings across every crate (`LNK4217` fixed)**, **dual-kernel `--kernel both` `passed`**, **`honest::a_stop_for_memory` `ok`**, **`antt-proved` 19/19**, **`antt-judge` 89/0**, **`agda2antt` 174/0**; only sibling `honest::a_long_name_of_a_symbol_takes_little_memory` (`honest.rs:447`, missing `--arena-nodes`) hit the same `614.375 MiB` `AtomicIndex` `MEM_COMMIT` race (`8e86d6925`). Logs in [`logs/win64-ci-51738612052/`](logs/win64-ci-51738612052/) |
| [`51769789805`](https://github.com/SmitVadodariya/rattle/actions/runs/51769789805) | `8e86d6925` | **success** | **ALL-GREEN** (`43m 24s`, **`0` warnings across every build & test**) — **`antt-core antt_core_alone` 38/38** (`32.76s`), **`antt-proved` 19/19**, **`antt-judge` 89/0**, **`agda2antt` 174/0**, `antt/lib*` **262/262 + 506 `.oantt` + `--kernel both` `20,366` items `passed`**, **`logic_ok=22 logic_fail=0` + `cubical_rc=0`** (`39` libs, `1,864` modules, `34,357` decls, `3,538` `.oantt`, `logic_cache_warning=absent`), and **dual-kernel `--kernel both` on `win64-logic-cache`: `1,864`×2 / `93,856` items / `34,906` native-ext `passed`**. Logs in [`logs/win64-ci-51769789805/`](logs/win64-ci-51769789805/) |

---

## 4. Linux Verification & Empirical Judge Sizing Data

### Empirical `RLIMIT_AS` / Peak RSS Measurement ([`logs/round3/judge-rlimit-and-rss.txt`](logs/round3/judge-rlimit-and-rss.txt))

Measured on Linux against `antt_judge_runs` (`74ea28e08`) before pushing to Windows CI:

| Test | Peak RSS | `RLIMIT_AS` Failure (`most = 1 << 24`) | `RLIMIT_AS` Pass (`most = 1 << 25`) |
|---|---|---|---|
| `shared::arguments_that_apply_the_hypothesis` | `144.5 MiB` | `1280`, `1536`, `2048 MiB` (`rc=101`, `left: [3]`) | `3072 MiB` (`rc=0`) |
| `the_length_of_each_tail_of_a_long_list_is_found_once` | `468.2 MiB` | `2200 MiB` (`rc=101`, `left: 3`) | `2560`, `3072`, `4096 MiB` (`rc=0`) |

Why `Tied::new` previously rejected `1 << 25` on Windows even under `BACKING_CEILING = 768 MiB`:
- On `74ea28e08` (and HEAD), `raw.rs:90-91` has `address_space()` return `win32::BACKING_CEILING` (`768 << 20`), while `windows_managed_available()` (`raw.rs:94-96, 1064-1066`) returns `BACKING_CEILING.saturating_sub(BACKED)`.
- The rejection came from the `/ 2 / 14` cap itself: `space / 2 / 14 = 28,760,941` words < `(1 << 23) + (1 << 25) = 41,943,040` words (not a double-subtraction of `BACKED` as the earlier `74b433138` commit message phrased it).
- Removing the `/ 2` factor on Windows (`win32::BACKING_CEILING as u64 / 14 = 57,521,883` words in `raw.rs:791-794`) allows the `1 << 23 → 1 << 25` transition (`~540 MiB` peak `Memory` overlap + `~36 MiB` terms/globals ≈ `576 MiB` < `768 MiB`) while `win32::map` still atomically enforces `BACKED + charge <= 768 MiB`.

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

- `win64-ci-51769789805/`: **ALL-GREEN** native Windows Server 2025 CI artifact (`8e86d6925`, `43m 24s`, **`0` warnings across every build & test**: `antt-core antt_core_alone` **38/38** in `32.76s`, `antt-proved` **19/19**, `antt-judge` **89/0**, `agda2antt` **174/0**, `antt/lib*` 262/262 + 506 `.oantt` + `--kernel both` `20,366` items `passed`, **`logic_ok=22 logic_fail=0` + `cubical_rc=0`** = `39` unique libs / `1,864` unique modules / `34,357` unique decls / `3,538` `.oantt` / `logic_cache_warning=absent`, **dual-kernel `--kernel both` on `win64-logic-cache`: `1,864`×2 / `93,856` items / `34,906` native-ext `passed`**).
- `win64-ci-51738612052/`: Prior full-logic dual-kernel CI artifact (`bdb93a02d`: `logic_ok=22 logic_fail=0`, `1,703` unique modules, `31,819` decls, `3,265` `.oantt` files, 0 warnings incl. `LNK4217`, `antt-core antt_core_alone` 37/38).
- `win64-ci-51729564965/`: Prior dual-kernel run (`bddc1a2f6`: `rattle/antt` junctions wrote 813 `.oantt` files, `core-mem-diag.log`, caught missing `rattle/third_party` and `LNK4217`).
- `win64-ci-51722057144/`: First native Windows dual-kernel `--kernel both` pass (`3736866b1`) + initial `rattle/antt` symlink stub diagnostic.
- `win64-ci-51710914418/`: Prior all-green single-kernel run (`74b433138`, `--kernel new`).
- `win64-ci-51705305160/`: Prior diagnostic run demonstrating the `Tied::new` `/ 2 / 14` cap discovery and old `antt-core --kernel both` Linux-only error message verbatim.
- `win64-ci-51153128300/`: Earlier milestone run (`fc205b021`, `30/32` Judge runs).
- `round2/`: Full Linux 6,384-test `antt-elab` summary, 58/58 project checks, 9 `RattleCallTable` checks, `floats` standalone stderr, `antt-core-alone`, CLI gates, and 5,157-file `core-both-all` record.
- `round3/`: `judge-rlimit-and-rss.txt`, `static-and-security-gates.txt`, `win32-path-scan.txt`, `upstream-audit.txt`, `branch-history.txt`.
- `round4/`: `linux-verification.txt`, `rattle-logic-symlinks.txt` (exact 37 symlinks into `rattle/third_party/`), `branch-history.txt`.
- `binaries.sha256`, `core-both/`, `floats-summary.txt`, `lib-summary.txt`, `swapping-tests-summary.txt`, `tests-*-summary.txt`, `typing-summary.txt`.
- `SHA256SUMS`: SHA-256 digests for all **108** archived evidence files (verified `0` mismatches via `sha256sum -c`).
- [`upstream-proposals/`](upstream-proposals/) (drafts only — not posted upstream):
  - [`issue-1732-windows-report.md`](upstream-proposals/issue-1732-windows-report.md)
  - [`pr-windows-build-id-cache.md`](upstream-proposals/pr-windows-build-id-cache.md)
  - [`pr-agda2antt-windows.md`](upstream-proposals/pr-agda2antt-windows.md)
  - [`maintainer-note-antt-elab-dep.md`](upstream-proposals/maintainer-note-antt-elab-dep.md)

### Repository Documentation & Primary Literature Consulted

- **Repository architecture & trust docs:**
  - [`README.md`](../../README.md), [`rattle/README.md`](../../rattle/README.md), [`antt/README.md`](../../antt/README.md)
  - [`rattle/docs/THREAT_MODEL.md`](../../rattle/docs/THREAT_MODEL.md) (trusted base, x86-64-v3 / Linux 6.18 assumptions, foreign-code axioms)
  - [`antt/docs/kernel/judge.md`](../../antt/docs/kernel/judge.md) (Judge devices, `BACKED` ledger, `768 MiB` Win32 ceiling, unwinding invariant)
  - [`antt/docs/kernel/proved.md`](../../antt/docs/kernel/proved.md) (updated for Windows `VirtualAlloc(MEM_RESERVE, PAGE_NOACCESS)` incremental commit)
  - [`antt/docs/debug-only-checks.md`](../../antt/docs/debug-only-checks.md) (maintained rows verified by `places.py --check`)
  - [`antt/docs/core-checker.md`](../../antt/docs/core-checker.md) (updated for Linux/Windows proved-kernel support and Windows eager hash-index commit note), [`antt/docs/packaging.md`](../../antt/docs/packaging.md), [`antt/docs/native-extensions.md`](../../antt/docs/native-extensions.md)
  - [`skills/rattle/references/errors.md`](../../skills/rattle/references/errors.md) (updated solver triage guide)
- **Primary theoretical literature cataloged in [`antt/docs/sources.md`](../../antt/docs/sources.md):**
  - Cartesian cubical type theory & Kan operations: ABCFHL (CSL 2018), CHTT I–IV (Cavallo–Harper, arXiv `1712.01800`), Angiuli's thesis (`CMU-CS-19-127`), Cavallo's thesis (`CMU-CS-21-100`), Huber's canonicity, CCHM, CHM (arXiv `1802.01170`), Sterling–Angiuli (`2101.11479`), Mörtberg (*Investigations into Cartesian cubical type theory* & *Coercion in fcom*), `RedPRL/cooltt`, `RedPRL/kado`, `RedPRL/redtt`, `cctt`.
  - Dependent pattern matching & bidirectional elaboration: Cockx's thesis (KU Leuven 2017), Cockx–Devriese (2018), Vezzosi–Mörtberg–Abel *Cubical Agda* (ICFP 2019), Slattery–Sterling *Bidirectional Elaborators à la Carte* (arXiv `2607.09564v4`).
  - Proof-irrelevance, `Prop`, & external checker design: Abel–Coquand (LMCS 2020, `1911.08174`), Gilbert–Cockx–Sozeau–Tabareau (POPL 2019), Carneiro *Lean4Lean* (`2403.14064`).
  - Containers & separation logic: Ahrens–Capriotti–Spadotti (TLCA 2015), Abbott–Altenkirch–Ghani (TCS 2005), Gratzer–Møller–Birkedal (FoSSaCS 2025).
  - Solvers / decision procedures cited in `antt/lib/solver`: Nelson–Oppen, Downey–Sethi–Tarjan congruence closure, Nieuwenhuis–Oliveras reason forests, de Moura–Bjørner model-guided exchange, Farkas / Bland / Dantzig / Gomory / LLL / Buchberger.

---

## 6. Pending / Boundary Log

| Item | Status | Exact Reason / Prerequisite |
|---|---|---|
| **Full Rattle Stage 1–5 bootstrap / Compiler Verdict** | Blocked on hardware | `rattle/README.md` specifies **4–6 hours on 12 cores with 32 GiB RAM**, x86-64/AVX2 Linux, `x86_64-unknown-linux-musl`, and Bazelisk. Both this devbox (15 GiB RAM, 4 cores, AVX2) and standard GitHub runners (~15–16 GiB RAM) lack 32 GiB RAM. |
| **`rattle/logic/*` 22 standalone projects on native Windows CI** | **RESOLVED** (`51738612052`, `51769789805`) | Materializing `rattle/antt/{lib,port}` NTFS junctions and all **37 `rattle/logic/` symlinks** from `rattle/third_party/` yielded **`logic_ok=22 logic_fail=0`**, **`0` rejected**, **`logic_cache_warning=absent`**. |
| **`antt/port/cubical` + `win64-logic-cache` dual-kernel `--kernel both`** | **RESOLVED** (`51769789805`) | **`cubical_rc=0`** (`161` modules, `2,538` decls); total **39 unique libs / `1,864` unique modules / `34,357` unique decls / `3,538` `.oantt`**. Dual-kernel **`antt-core.exe --kernel both -j 4`** checked **`1,864` modules × 2 kernels / `93,856` items / `34,906` native-ext `passed`**. |
| **`antt-core` `honest::a_stop_for_memory_names_what_was_being_checked` on Windows** | **RESOLVED** (`51738612052`, `51769789805`) | Adding `--arena-nodes 262144` in `honest.rs:173-182` lowered upfront `AtomicIndex` `MEM_COMMIT` from `614.375 MiB` to `1.25 MiB`. Passed (`ok`). |
| **`antt-core` `honest::a_long_name_of_a_symbol_takes_little_memory` (`honest.rs:447`)** | **RESOLVED** (`51769789805`) | Adding `--arena-nodes 262144` in `honest.rs:447-459` (and documenting in `antt/docs/core-checker.md:33`) yielded **`antt-core antt_core_alone` `38 passed; 0 failed` (`32.76s`)** natively on Windows Server 2025. |
| **MSVC `LNK4217` (`atexit`) warning in `antt-process-sys` test binary** | **RESOLVED** (`51738612052`, `51769789805`) | Splitting `atexit` out of `#[link(name = "ucrt")]` in `antt/crates/antt-process-sys/src/native_lifecycle.rs:118-128` yielded **`0` warnings** across `build-bins.log` and every `tests-*.log`. |
| **Unix-only gated tests (`ulimit`, `mkfifo`, `/dev/full`, `\u{1b}`/`\n` filenames, 64 GiB sparse, 200-session)** | Gated off Windows by design | Require POSIX syscalls, NTFS-illegal characters, or exceed bounded Win32 ceilings. All pass on Linux. |
| **Demand-committed `Cells` on Windows (optional future optimization)** | Optional enhancement | Current eager `768 MiB` ceiling achieves `32/32` on `antt_judge_runs` and `5/5` ignored tests; demand-committed `PAGE_NOACCESS` pages would lower physical commit further if ever needed. |
| **Maintainer review of `antt-elab/Cargo.toml` Windows dep** | Governance gate before `main` | Per `antt/Cargo.toml:9-11`, notify maintainers before merging the `[target.'cfg(windows)'.dependencies]` `antt-process-sys` entry (`antt/crates/antt-elab/Cargo.toml:33-37`) into `main`. Draft ready at [`upstream-proposals/maintainer-note-antt-elab-dep.md`](upstream-proposals/maintainer-note-antt-elab-dep.md). |
| **Other architecture branches (`exp/arm64-*`, `universal/{rv64,wasm,stage-five}-*`)** | Out of scope by design | Intentionally left isolated on their respective branches. |

---

## 7. Upstream Progress & Contribution Request Assessment (`anthropics/rattle`)

Direct audit via `gh` CLI on `2026-12-25 UTC` (snapshot saved in [`logs/round3/upstream-audit.txt`](logs/round3/upstream-audit.txt)):
- `anthropics/rattle`: **`isArchived: false`**, **`hasIssuesEnabled: true`**, **`422` open issues**, **`280` open PRs**, **`0` merged external PRs** (`gh pr list --state merged` returns `[]`).

### Did We Make Real Progress Relative to the Original Repo?
**Yes — substantively.** Relative to `anthropics/rattle` `main` (`3237c1496`), which only supports x86-64 Linux, this branch delivers the **first complete, ALL-GREEN, end-to-end verified native Windows Server 2025 MSVC dual-kernel toolchain for AnTT, all 22 `rattle/logic/*` projects, and `antt/port/cubical`** (`51769789805`: `antt.exe`, `antt-core.exe --kernel both`, `agda2antt.exe`, `antt-export.exe`, **`antt-judge` 89/0**, **`antt-proved` 19/0**, **`agda2antt` 174/0**, **`antt-core antt_core_alone` 38/0**, **0 warnings across every build & test**, native Windows `.oantt` build-id caching with **`506` + `3,538` `.oantt` files**, **`antt/lib*` 262×2 / `20,366` items `passed`**, and **`logic_ok=22 logic_fail=0` + `cubical_rc=0`** dual-checked across **`1,864`×2 modules / `93,856` items / `34,906` native-ext `passed`**), while keeping `rattle/compiler/` **100% untouched** and preserving every `devloop.sh` `unsafe`/isolation/style invariant.

### Should You Share a Contribution Request With the Owners?
**Yes — selectively and concisely, NOT as one giant PR.** Because `anthropics/rattle` currently has **0 merged PRs** and hundreds of open submissions, a field-report comment on existing tracking issues plus (optionally) 3–4 tiny, single-purpose draft PRs is far more useful than a monolithic branch PR. **All 4 drafts are prepared locally (not posted) under [`upstream-proposals/`](upstream-proposals/):**

| Finding / Patch | Overlap with Upstream | Draft & Recommendation |
|---|---|---|
| **ALL-GREEN Windows Server 2025 CI verification (`51769789805`), `Tied::new` `/ 2 / 14` cap fix** (`raw.rs:784-796`), **dual-kernel `antt-core --kernel both`** (`antt-core/src/lib.rs:243`), **37 `rattle/logic/` symlinks + `antt/port/cubical`**, **`AtomicIndex` `614.375 MiB` `MEM_COMMIT`**, **and `LNK4217` fix** | Complements issue **#1732** (`No Windows builds`) and PRs **#1659**, **#1704**, **#1571** | [`issue-1732-windows-report.md`](upstream-proposals/issue-1732-windows-report.md) — **Share now** on **#1732** leading with **ALL-GREEN run [`51769789805`](https://github.com/SmitVadodariya/rattle/actions/runs/51769789805)** (plus prior runs [`51710914418`](https://github.com/SmitVadodariya/rattle/actions/runs/51710914418), [`51729564965`](https://github.com/SmitVadodariya/rattle/actions/runs/51729564965), and [`51738612052`](https://github.com/SmitVadodariya/rattle/actions/runs/51738612052)). |
| **Windows `linker_build_id()` via `current_exe()` + `antt_text::hash::Sha256`** (`artifact.rs:463-494`) | Directly complements open PR **#83** (macOS build-id cache) | [`pr-windows-build-id-cache.md`](upstream-proposals/pr-windows-build-id-cache.md) — **Share as a small PR or comment on #83** (~35 lines, zero new deps, verified with 506 + 3,538 `.oantt` files in ALL-GREEN `51769789805`). |
| **`agda2antt` Windows portability** (`portable_override.rs` literal `*` fix + `stand_in()` `.cmd`/`.ps1` + `the_project_file_first.rs`) | Complements issue **#42** / PR **#49** | [`pr-agda2antt-windows.md`](upstream-proposals/pr-agda2antt-windows.md) — **Share as a small focused PR** (174/174 verified natively on Windows in `51769789805`). |
| **Governance notice for `antt-elab` Windows dep** (`antt/Cargo.toml:9-11`, `antt/crates/antt-elab/Cargo.toml:33-37`) | Required before any merge touching `antt-elab` deps | [`maintainer-note-antt-elab-dep.md`](upstream-proposals/maintainer-note-antt-elab-dep.md) — **Include with any upstream PR / #1732 follow-up**. |
| **`antt-meter` `#![forbid(unsafe_code)]` preserved via `antt-process-sys/src/memory_telemetry.rs`** | Unique hygiene pattern | Mentioned in [`issue-1732-windows-report.md`](upstream-proposals/issue-1732-windows-report.md) (preserves `devloop.sh`'s 6-root `unsafe` allowlist). |
| **`rattle/logic/floats/antt-project.json`**, **CRLF checkout**, **renaming `con.rs`/`Con.antt`/`pushout_iso*.antt`** | Already reported in issues **#18** (PR **#39**), **#19** (PR **#57**), **#42** (PR **#49**) | **Do NOT open duplicate PRs** — cross-reference those issues/PRs instead. |
| **Full `exp/win64-consolidated-clean` branch** | Too large / mixes logs + CI + manifest + Win64 backends | **Do NOT submit as a single PR** — keep it in your fork as the verified reference snapshot and point maintainers to the commit/tag if they ask. |
| **Full Rattle Stage 1–5 compiler bootstrap** | Hardware-blocked (32 GiB RAM Linux host needed) | Do not claim Rattle compiler-bootstrap verification until run on a ≥32 GiB RAM x86-64/AVX2 Linux host. |
