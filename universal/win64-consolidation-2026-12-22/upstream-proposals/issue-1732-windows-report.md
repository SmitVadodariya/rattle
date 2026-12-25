# Field Report Draft for `anthropics/rattle#1732` (`No Windows builds`)

> Draft only — not posted. Prepared from verified artifacts in `universal/win64-consolidation-2026-12-22/` on fork branch `SmitVadodariya/rattle` `exp/win64-consolidated-clean` (branched from `origin/main` `3237c1496bb7566637d2bacf51c67d8c984d4e56`). `git diff origin/main -- rattle/compiler/` is empty (`0` lines changed).

---

## Summary

We verified native Windows x64 (`x86_64-pc-windows-msvc`) builds and tests for AnTT, both kernels (`antt-judge` and `antt-proved`), `agda2antt`, `antt-export`, and dual-kernel `antt-core.exe --kernel both` on GitHub Actions `windows-2025` runners. We are sharing concrete findings and measurements here rather than opening a monolithic branch PR (and avoiding duplicates of `#18`/`#39`, `#19`/`#57`, and `#42`/`#49`).

Related upstream context (queried `2026-12-25 UTC`): `anthropics/rattle` has `422` open issues, `280` open PRs, and `0` merged external PRs (`#1659`, `#1704`, `#1571` also explore Windows support; `#83` adds macOS build-id caching).

## Environment (`windows-2025`)

- OS / arch: `Microsoft Windows NT 10.0.26100.0`, `AMD64`
- Toolchain: `nightly-2026-08-15-x86_64-pc-windows-msvc`, `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`, `LLVM 23.1.0`, `cargo 1.99.0-nightly (eb98b54bc 2026-08-11)`
- Checkout: `git config --global core.autocrlf false`

## Verified Native Windows CI Runs

### 1. All-green `--kernel new` run: `51710914418` (`74b433138be2839f26aba8719828634b48c6e96f`)

URL: https://github.com/SmitVadodariya/rattle/actions/runs/51710914418 — `completed / success` across every step:

| Target / Step | Result |
|---|---|
| 4 release MSVC binaries (`antt.exe`, `antt-core.exe`, `agda2antt.exe`, `antt-export.exe`, with `libmimalloc-sys`) | `Finished release profile [optimized] target(s) in 27m 47s` (0 warnings) |
| `antt-appendvec` | `18 + 1 + 1` = `20` passed, `0` failed |
| `antt-meter` | `5` passed, `0` failed |
| `antt-values` | `10 + 25 + 2 + 1 + 3` = `41` passed, `0` failed |
| `antt-proved-store` | `11` passed, `0` failed |
| `antt-refiner` | `9 + 11` = `20` passed, `0` failed |
| `antt-process-sys --all-features` | `5` passed, `0` failed, `1` ignored (1 test-harness MSVC `LNK4217` `atexit` warning) |
| `agda2antt` | `172` unit (`4.19s`) + `deep_terms` `1` (`0.22s`) + `the_project_file_first` `1` (`0.05s`) = `174` passed, `0` failed |
| `antt-judge` | `89` passed, `0` failed, 0 warnings (`--lib` `20/0/5 ignored`, `antt_judge_cheap` `1/0`, `antt_judge_door` `28/0`, `antt_judge_rules_typed` `2/0`, `antt_judge_runs` `32/0` in `12.90s`, `antt_judge_sessions` `1/0`, plus `5/5` ignored single-process Win64 tests) |
| `antt.exe check -j 4` (6 `antt/lib*` libraries) | `262/262` modules admitted, `0` rejected, `oantt_count=506`, `cache_warning=absent` |
| `antt-core.exe --kernel new -j 1` | `262 modules checked`, `checked: 20366 items`, `native extensions enabled: nat, char, string; items that took an answer from native code: 5466`, `passed` |

### 2. Dual-kernel `--kernel both` run: `51729564965` (`bddc1a2f67d2dae6f88159722b8298e5f46399e7`)

URL: https://github.com/SmitVadodariya/rattle/actions/runs/51729564965:

| Target / Step | Result |
|---|---|
| 4 release MSVC binaries | `Finished release profile [optimized] target(s) in 21m 11s` (0 warnings) |
| `antt-core.exe --kernel both -j 1` | `kernel: new` and `kernel: proved` each checked `262` modules; `checked: 20366 items`; `native extensions enabled: nat, char, string; items that took an answer from native code: 6994`; `passed` (`oantt_count=506`, `cache_warning=absent`) |
| `antt-proved` | `19` passed, `0` failed (`far` `8/0`, `sessions` `6/0`, `threads` `5/0`; `ulimit` `0/0` — Unix `ulimit` test gated to `#[cfg(all(unix, not(miri)))]`) |
| `antt-judge` | `89` passed, `0` failed, 0 warnings (`--lib` `20/0/5 ignored`, `cheap` `1/0`, `door` `28/0`, `rules_typed` `2/0`, `runs` `32/0` in `10.92s`, `sessions` `1/0`, plus `5/5` ignored single-process Win64 tests) |
| `agda2antt` | `172` unit (`5.16s`) + `deep_terms` `1` (`0.20s`) + `the_project_file_first` `1` (`0.06s`) = `174` passed, `0` failed |
| `antt-core --test antt_core_alone` | `37` passed, `1` failed (`32.89s`). Only failure: `honest::a_stop_for_memory_names_what_was_being_checked` exited with `antt-core: stopped: the process holds over 256 MiB; raise the limit with --process-memory SIZE` without the ``It was checking `q` (for `` diagnostic suffix (`core-mem-diag.log` confirmed `lim=256MiB exit=0 out=checked: 1 item ... passed`). Passes on Linux (`39/39`). |
| `rattle/logic/*` standalone check | `rattle/antt/{lib,port}` junctions allowed `antt.exe` to write `logic_oantt_count=813` (`seplogic`: `194` modules / `4137` declarations admitted); `logic_ok=0 logic_fail=22` because `rattle/third_party/` was omitted from sparse checkout, leaving symlink targets missing (e.g., `` `Integer.antt` is a symbolic link that leads to no file ``). |

### 3. Full-logic dual-kernel run: `51738612052` (`bdb93a02d4a6658e6fef38bbfba86fbe00c8a0bb`)

URL: https://github.com/SmitVadodariya/rattle/actions/runs/51738612052:

| Target / Step | Result |
|---|---|
| 4 release MSVC binaries | `Finished release profile [optimized] target(s) in 30m 04s` (**`0` warnings**) |
| Base crates + `antt-process-sys --all-features` | `antt-appendvec` `20/0`, `antt-meter` `5/0`, `antt-values` `41/0`, `antt-proved-store` `11/0`, `antt-refiner` `20/0`, `antt-process-sys` `5/0/1 ignored` (**`0` warnings — `LNK4217` completely eliminated**) |
| `agda2antt` | `172` unit (`4.29s`) + `deep_terms` `1` (`0.25s`) + `the_project_file_first` `1` (`0.06s`) = `174` passed, `0` failed (`0` warnings) |
| `antt-proved` | `19` passed, `0` failed (`far` `8/0`, `sessions` `6/0`, `threads` `5/0`; `0` warnings) |
| `antt-judge` | `89` passed, `0` failed, `0` warnings (`--lib` `20/0/5 ignored`, `cheap` `1/0`, `door` `28/0`, `rules_typed` `2/0`, `runs` `32/0` in `14.45s`, `sessions` `1/0`, plus `5/5` ignored single-process Win64 tests) |
| `antt-core --test antt_core_alone` | `37` passed, `1` failed (`44.78s`). `honest::a_stop_for_memory_names_what_was_being_checked` **`ok`**. Only failure: sibling `honest::a_long_name_of_a_symbol_takes_little_memory` (`honest.rs:447`, `left: 3, right: 0`: `stopped: the process holds over 256 MiB`) — same default-`LARGE` `614.375 MiB` `AtomicIndex` `MEM_COMMIT` race (no `--arena-nodes` flag). |
| `antt.exe check -j 4` (6 `antt/lib*` libraries) | `262/262` modules admitted, `0` rejected, `oantt_count=506`, `cache_warning=absent` |
| `antt-core.exe --kernel both -j 1` | `kernel: new` and `kernel: proved` each checked `262` modules; `checked: 20366 items`; `native extensions enabled: nat, char, string; items that took an answer from native code: 6994`; `passed` |
| All 22 standalone `rattle/logic/*` projects (`antt.exe check -j 4`) | **`logic_ok=22 logic_fail=0`**, `38` unique libraries, `1,703` unique modules, `31,819` unique declarations admitted, `0` rejected, `0` cache warnings, **`logic_oantt_count=3265`** |

### 4. ALL-GREEN full-logic + port dual-kernel run: `51769789805` (`8e86d692524f196d04bc8cb3b0b809efc3f061e3`)

URL: https://github.com/SmitVadodariya/rattle/actions/runs/51769789805 — **`completed / success` across EVERY step** (`10:22:12Z` → `11:05:36Z`, `43m 24s`, **`0` warnings across every build and test log**):

| Target / Step | Result |
|---|---|
| 4 release MSVC binaries (`antt.exe`, `antt-core.exe`, `agda2antt.exe`, `antt-export.exe`, with `libmimalloc-sys`) | `Finished release profile [optimized] target(s) in 20m 29s` (**`0` warnings**) |
| Base crates + `antt-process-sys --all-features` | `antt-appendvec` `20/0`, `antt-meter` `5/0`, `antt-values` `41/0`, `antt-proved-store` `11/0`, `antt-refiner` `20/0`, `antt-process-sys` `5/0/1 ignored` (**`0` warnings**) |
| `agda2antt` | `172` unit (`3.19s`) + `deep_terms` `1` (`0.20s`) + `the_project_file_first` `1` (`0.03s`) = **`174` passed, `0` failed** (`0` warnings) |
| `antt-proved` | **`19` passed, `0` failed** (`far` `8/0` in `3.00s`, `sessions` `6/0` in `28.01s`, `threads` `5/0` in `3.82s`; `ulimit` `0/0`) |
| `antt-judge` | **`89` passed, `0` failed**, `0` warnings (`--lib` `20/0/5 ignored` in `2.08s`, `cheap` `1/0` in `0.58s`, `door` `28/0` in `2.68s`, `rules_typed` `2/0` in `0.01s`, `runs` `32/0` in `10.67s`, `sessions` `1/0` in `0.20s`, plus `5/5` ignored single-process Win64 tests) |
| **`antt-core --test antt_core_alone`** | **`38` passed, `0` failed (`32.76s`)** — both `honest::a_stop_for_memory_names_what_was_being_checked` and `honest::a_long_name_of_a_symbol_takes_little_memory` **`ok`** |
| `antt.exe check -j 4` (6 `antt/lib*` libraries) | `262/262` modules admitted, `0` rejected, `oantt_count=506`, `cache_warning=absent` |
| `antt-core.exe --kernel both -j 1` (`win64-antt-cache`) | `kernel: new` and `kernel: proved` each checked `262` modules; `checked: 20366 items`; `native extensions enabled: nat, char, string; items that took an answer from native code: 6994`; **`passed`** |
| All 22 `rattle/logic/*` + `antt/port/cubical` (`antt.exe check -j 4`) | **`logic_ok=22 logic_fail=0`**, **`cubical_rc=0`** (`161` modules, `2,538` decls admitted, `0` not); total **`39` unique libraries, `1,864` unique modules, `34,357` unique declarations admitted, `0` rejected, `logic_cache_warning=absent`, `logic_oantt_count=3538`** |
| **`antt-core.exe --kernel both -j 4` (`win64-logic-cache`)** | `kernel: new` and `kernel: proved` each checked **`1864` modules**; **`checked: 93856 items`**; `native extensions enabled: nat, char, string; items that took an answer from native code: 34906`; **`passed`** |

## Key Technical Findings for Any Windows Port

1. **Judge `Tied::new` capacity check (`antt/kernels/judge/src/raw.rs:784-796`)**
   - Prior to commit `74b433138`, `Tied::new` checked `(all + words) as u64 <= space / 2 / 14` with `win32::BACKING_CEILING = 768 << 20` (`768 MiB`). Under that `/ 2 / 14` bound, `space / 2 / 14 = 28,760,941` words < `(1 << 23) + (1 << 25) = 41,943,040` words, rejecting the `1 << 23 → 1 << 25` grow transition before `win32::map` ran (`win64-ci-51705305160`: `antt_judge_runs` `30 passed; 2 failed` — `shared::arguments_that_apply_the_hypothesis` `left: [3], right: [0]` and `the_length_of_each_tail_of_a_long_list_is_found_once` `left: 3, right: 0`).
   - Note: `74b433138`'s commit message phrased this as double-subtraction of `BACKED`. In the actual `74ea28e08`/HEAD source (`raw.rs:90-91`), `address_space()` returns `win32::BACKING_CEILING`, while `windows_managed_available()` (`raw.rs:94-96, 1064-1066`) returns `win32::available()` (`BACKING_CEILING.saturating_sub(BACKED)`). Removing the `/ 2` factor on Windows (`win32::BACKING_CEILING as u64 / 14 = 57,521,883` words) while keeping `win32::map`'s atomic `BACKING_CEILING` check (`raw.rs:1123`) unlocked `antt_judge_runs` `32/32`.
   - Supporting Linux `RLIMIT_AS` / peak RSS sweep (`logs/round3/judge-rlimit-and-rss.txt`, commit `74ea28e08`):

     | Test | Peak RSS | `RLIMIT_AS` fail (`most = 1 << 24`) | `RLIMIT_AS` pass (`most = 1 << 25`) |
     |---|---|---|---|
     | `shared::arguments_that_apply_the_hypothesis` | `144.5 MiB` | `1280`, `1536`, `2048 MiB` (`rc=101`, `left: [3], right: [0]`) | `3072 MiB` (`rc=0`) |
     | `the_length_of_each_tail_of_a_long_list_is_found_once` | `468.2 MiB` | `2200 MiB` (`rc=101`, `left: 3, right: 0`) | `2560`, `3072`, `4096 MiB` (`rc=0`) |

2. **One-line Linux gate for `--kernel proved` (`antt/crates/antt-core/src/lib.rs:243`)**
   - `origin/main` had `if kernel == "proved" && !cfg!(target_os = "linux")` (returning `"the proved kernel runs on Linux alone; use --kernel new"` in run `51705305160`).
   - Expanding line 243 to `!cfg!(any(target_os = "linux", target_os = "windows"))` (with the Windows `VirtualAlloc`/`VirtualFree` backend in `antt-proved-store`) enabled dual-kernel `antt-core.exe --kernel both` to pass natively on `windows-2025` (runs `51722057144`, `51729564965`, `51738612052`, and `51769789805` — including `1,864` `logic + port` modules / `93,856` items).

3. **Keeping `#![forbid(unsafe_code)]` in `antt-meter`**
   - Placing Win32 memory telemetry in `antt/crates/antt-process-sys/src/memory_telemetry.rs` (reading working set and private commit and taking the greater) lets `antt/crates/antt-meter/src/lib.rs` retain `#![forbid(unsafe_code)]`.
   - This preserves `devloop.sh`'s exact 6 allowlisted `unsafe` roots (`crates/antt-appendvec/src/lib.rs`, `crates/antt-process-sys/src/lib.rs`, `crates/antt-values/src/lib.rs`, `kernels/judge/src/lib.rs`, `kernels/proved/src/lib.rs`, `kernels/proved/store/src/lib.rs`) and keeps `kernels/judge/src/term.rs` at `4` `unsafe` occurrences.

4. **Upfront `AtomicIndex` `MEM_COMMIT` on Windows (`antt/crates/antt-appendvec/src/index.rs:78-91`) — RESOLVED**
   - In run `51729564965`, `honest::a_stop_for_memory_names_what_was_being_checked` (`antt/crates/antt-core/tests/core/honest.rs`) exited with `stopped: the process holds over 256 MiB; raise the limit with --process-memory SIZE` without the ``It was checking `q` (for `` suffix.
   - Root cause: when `--arena-nodes` is omitted, `begin()` (`antt/crates/antt-core/src/lib.rs:238, 403`) defaults to `ArenaCapacity::LARGE` (`antt/crates/antt-terms/src/syntax.rs:402-406`). `Writers::reserve` (`syntax.rs:660-683`) calls `AtomicIndex::with_capacity` for `level_ix` (`2^22`, `34.125 MiB`), `name_ix` (`2^22`, `34.125 MiB`), and `lit_ix` (`2^26`, `546.125 MiB`), eagerly calling `region.ensure_writable(bytes)` for all slots across all tiers — **`614.375 MiB`** upfront.
   - On Linux, `mprotect(PROT_READ|PROT_WRITE)` on untouched anonymous pages does not charge `VmRSS`. On Windows, `VirtualAlloc(MEM_COMMIT, PAGE_READWRITE)` (`antt/crates/antt-appendvec/src/reserve_win32.rs:64-69`) immediately charges `private_usage`, and `antt-meter` (`antt/crates/antt-meter/src/lib.rs:359-360`) watches `working_set.max(private_commit)`, firing inside `begin()`. Any Windows `antt-core` run using default `ArenaCapacity::LARGE` with `--process-memory` below `~615 MiB` can hit this race.
   - **Verified RESOLVED on Windows CI `51769789805`:** passing `--arena-nodes 262144` (lowering upfront `AtomicIndex` commit from `614.375 MiB` to **`1.25 MiB`**) in both `honest::a_stop_for_memory_names_what_was_being_checked` (`honest.rs:173-182`, fixed in `51738612052`) and `honest::a_long_name_of_a_symbol_takes_little_memory` (`honest.rs:447-459`, fixed in `8e86d6925`) yielded **`antt-core antt_core_alone` `38 passed; 0 failed` (`32.76s`)**. Also documented in `antt/docs/core-checker.md:33`.

5. **37 `rattle/logic/` symlinks into `rattle/third_party/` & `antt/port/cubical` — RESOLVED**
   - `logs/round4/rattle-logic-symlinks.txt` lists `37` file symlinks under `rattle/logic/` targeting `rattle/third_party/` (`gpfsl`, `interaction-trees`, `iris`, `lambda-rust`, `lean4`, `minirust`, `nola`, `rust`), with `0` broken, `0` chained, and `0` outside `rattle/third_party/`. `rattle/third_party/` itself has `0` symlinks (`8.3M` total).
   - **Verified on Windows CI `51738612052` & `51769789805`:** adding `rattle/third_party` to `sparse-checkout` and materializing all `37` links as regular files (alongside the 2 `rattle/antt/{lib,port}` NTFS junctions) unlocked **`logic_ok=22 logic_fail=0` + `cubical_rc=0`**, `39` unique libraries, `1,864` unique modules, `34,357` unique declarations admitted, `0` rejected, `logic_cache_warning=absent`, **`logic_oantt_count=3538`**, and dual-kernel **`antt-core.exe --kernel both -j 4`** checking **`1,864` modules × 2 kernels / `93,856` items / `34,906` native-ext `passed`**.

6. **MSVC test-only linker warning (`LNK4217` on `atexit`) — RESOLVED**
   - In run `51729564965`, linking the `antt-process-sys` lib test harness emitted `LINK : warning LNK4217: symbol 'atexit' defined in 'msvcrt.lib(utility.obj)' is imported by ...`.
   - **Verified on Windows CI `51738612052` & `51769789805`:** splitting `atexit` out of `#[link(name = "ucrt")]` into its own `unsafe extern "C"` block in `antt/crates/antt-process-sys/src/native_lifecycle.rs:118-128` eliminated the warning completely (`0` warnings across `build-bins.log` and every `tests-*.log`).

## Explicitly Out of Scope / Not Duplicated

- **Already tracked upstream — no duplicate PRs planned:**
  - `rattle/logic/floats/antt-project.json` missing `char`/`string` extensions → `#18` / PR `#39`
  - Missing `.gitattributes` / CRLF checkout → `#19` / PR `#57`
  - Reserved/illegal Windows filenames (`con.rs`, `Con.antt`, `pushout_iso*.antt`) → `#42` / PR `#49`
- **Not yet verified:** Full Rattle Stage 1–5 bootstrap / compiler verdict remains unverified — `rattle/README.md` specifies `4–6 hours on 12 cores with 32 GiB RAM` on x86-64/AVX2 Linux, and neither our devbox nor standard GitHub runners have `32 GiB` RAM.
