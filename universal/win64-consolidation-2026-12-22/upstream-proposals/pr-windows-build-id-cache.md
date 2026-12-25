# Draft PR: `antt-elab`: compute executable build id via SHA-256 on Windows

> Draft only — not opened. Complements open PR `anthropics/rattle#83` (`antt: read the build id on macOS, so that the cache works there`).

---

## Motivation

On Windows, `linker_build_id()` in `antt/crates/antt-elab/src/artifact.rs` previously tried to open `/proc/self/exe` and parse an ELF `PT_NOTE` `NT_GNU_BUILD_ID` note, disabling the `.oantt` cache on every run.

## Change

In `antt/crates/antt-elab/src/artifact.rs` (commit `74ea28e08e1e9702ba9ad8b0a2b52ccb1f016457`, leaving the Linux `/proc/self/exe` + ELF path untouched under `#[cfg(not(windows))]`):

- Add `#[cfg(windows)] fn linker_build_id() -> Result<String, String>` (`artifact.rs:465-494`, 30 lines): resolves `std::env::current_exe()`, streams the binary in `64 * 1024`-byte chunks through the repo's existing `antt_text::hash::Sha256`, and returns `hasher.finish().to_hex()`.
- Gate the ELF-only helpers `build_id_of` (`artifact.rs:500-501`) and `build_id_among` (`artifact.rs:555-556`) with `#[cfg(any(not(windows), test))]` so Windows builds stay warning-free while unit tests still exercise ELF parsing on every platform.
- Enable `the_build_stamp_names_sources_and_executable` (`artifact.rs:6528-6530`) on Windows via `#[cfg(any(target_os = "linux", windows))]`.

Zero new dependencies are introduced (reuses `antt_text::hash::Sha256`).

*(Note: if submitted standalone, omit the unrelated `SOURCE_STAMP_CRATES` assertion edit at `artifact.rs:6544-6548`, which belongs to the separate Windows-only `antt-process-sys` dependency in `antt/crates/antt-elab/Cargo.toml:36-37`.)*

## Verification

- **Native Windows Server 2025 (`windows-2025`, `x86_64-pc-windows-msvc`):**
  - Run [`51710914418`](https://github.com/SmitVadodariya/rattle/actions/runs/51710914418) (`74b433138be2839f26aba8719828634b48c6e96f`): `antt.exe check -j 4` admitted `262/262` modules across 6 `antt/lib*` libraries (`oantt_count=506`, `cache_warning=absent`); `antt-core.exe --kernel new -j 1` checked `262` modules, `20366` items (`5466` native-ext), `passed`.
  - Run [`51729564965`](https://github.com/SmitVadodariya/rattle/actions/runs/51729564965) (`bddc1a2f67d2dae6f88159722b8298e5f46399e7`): `oantt_count=506`, `cache_warning=absent`; dual-kernel `antt-core.exe --kernel both -j 1` checked `262` modules under both `kernel: new` and `kernel: proved`, `checked: 20366 items`, `native extensions enabled: nat, char, string; items that took an answer from native code: 6994`, `passed`.
  - Run [`51738612052`](https://github.com/SmitVadodariya/rattle/actions/runs/51738612052) (`bdb93a02d4a6658e6fef38bbfba86fbe00c8a0bb`): `oantt_count=506`, `cache_warning=absent`; dual-kernel `antt-core.exe --kernel both -j 1` checked `262` modules under both `kernel: new` and `kernel: proved`, `checked: 20366 items`, `native extensions enabled: nat, char, string; items that took an answer from native code: 6994`, `passed`; all 22 standalone `rattle/logic/*` projects passed (`logic_ok=22 logic_fail=0`, `logic_oantt_count=3265`, `0` cache warnings).
  - Run [`51769789805`](https://github.com/SmitVadodariya/rattle/actions/runs/51769789805) (`8e86d692524f196d04bc8cb3b0b809efc3f061e3`, **ALL-GREEN**): `oantt_count=506`, `cache_warning=absent`; dual-kernel `antt-core.exe --kernel both -j 1` checked `262` modules / `20366` items (`6994` native-ext) `passed`; all 22 `rattle/logic/*` + `antt/port/cubical` passed (`logic_ok=22 logic_fail=0`, `cubical_rc=0`, `logic_cache_warning=absent`, `logic_oantt_count=3538`); dual-kernel `antt-core.exe --kernel both -j 4` on `win64-logic-cache` checked `1864` modules × 2 kernels / `93856` items (`34906` native-ext) `passed`.
- **Linux (`x86_64-unknown-linux-gnu`):**
  - `antt-elab` `artifact::header_tests` re-run on `74ea28e08`: `17 passed, 0 failed` (`0.81s`).
  - `cargo check --target x86_64-pc-windows-msvc -p antt-elab --lib`: exit `0` (`0` warnings).
  - `cargo clippy -p antt-judge -p antt-elab -p agda2antt --all-targets -- -D warnings`: exit `0`.

## Notes

- Trade-off vs. `#83`: hashing the full executable avoids PE header parsing / PDB dependencies and catches any binary change, at the cost of reading the binary once per process start (`build_stamp()` is cached in a static).
