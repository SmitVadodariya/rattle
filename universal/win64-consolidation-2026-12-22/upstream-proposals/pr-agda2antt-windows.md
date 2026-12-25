# Draft PR: `agda2antt`: Windows portability for override scanning and test shims

> Draft only — not opened. Complements `anthropics/rattle#42` and PR `#49` (`Rename paths Windows cannot check out (CON, *)`). Does **not** duplicate the repository filename renames (`con.rs`, `Con.antt`, `pushout_iso*.antt`).

---

## Motivation

On native Windows Server 2025 (`x86_64-pc-windows-msvc`), `agda2antt`'s override validation and Agda stand-in test harnesses hit `ERROR_INVALID_NAME (123)` on a literal `*` lookup, Unix-only `PermissionsExt`, and `#!/bin/sh` scripts.

## Changes

1. **`antt/tools/agda2antt/src/portable_override.rs`** (64 lines, new module)
   - Defines a bijection solely for `Cubical.Hits.Pushout.Properties` / `pushout_iso*` ↔ `pushout_iso-star.override` (disjoint extension so ordinary `pushout_iso-star` declarations retain `.antt`).
   - `validate()` scans the directory with `std::fs::read_dir` instead of querying a literal `*` path, preventing Win32 `ERROR_INVALID_NAME (123)` while still rejecting directories that contain both `pushout_iso-star.override` and `pushout_iso*.antt`.
2. **`antt/third_party/agda/tools/agda2antt/src/agda.rs`** (commit `74ea28e08e1e9702ba9ad8b0a2b52ccb1f016457`, `+59/-1` lines)
   - Keeps the existing `#[cfg(unix)]` shell `stand_in()`, `LOADS`, `answers()`, and test scripts intact.
   - Adds `#[cfg(windows)]` `stand_in()` emitting `agda.ps1` + `agda.cmd` wrapper (`powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%~dp0agda.ps1"`) and matching PowerShell `LOADS`, `answers()`, and test bodies.
3. **`antt/tools/agda2antt/tests/the_project_file_first.rs`** (`+20/-4` lines)
   - Gates `use std::os::unix::fs::PermissionsExt;` and the `#!/bin/sh` stand-in under `#[cfg(unix)]`.
   - Adds a `#[cfg(windows)]` `agda.cmd` shim (`@echo off\r\ntype nul > "..."\r\nexit /b 1\r\n`).

## Verification

- **Native Windows Server 2025 (`windows-2025`, `x86_64-pc-windows-msvc`):**
  - Run [`51710914418`](https://github.com/SmitVadodariya/rattle/actions/runs/51710914418) (`74b433138be2839f26aba8719828634b48c6e96f`): `172 passed; 0 failed` unit (`4.19s`) + `deep_terms` `1 passed; 0 failed` (`0.22s`) + `the_project_file_first` `1 passed; 0 failed` (`0.05s`) = **`174 passed, 0 failed`**.
  - Run [`51729564965`](https://github.com/SmitVadodariya/rattle/actions/runs/51729564965) (`bddc1a2f67d2dae6f88159722b8298e5f46399e7`): `172 passed; 0 failed` unit (`5.16s`) + `deep_terms` `1 passed; 0 failed` (`0.20s`) + `the_project_file_first` `1 passed; 0 failed` (`0.06s`) = **`174 passed, 0 failed`**.
  - Run [`51738612052`](https://github.com/SmitVadodariya/rattle/actions/runs/51738612052) (`bdb93a02d4a6658e6fef38bbfba86fbe00c8a0bb`): `172 passed; 0 failed` unit (`4.29s`) + `deep_terms` `1 passed; 0 failed` (`0.25s`) + `the_project_file_first` `1 passed; 0 failed` (`0.06s`) = **`174 passed, 0 failed`** (`0` warnings).
  - Run [`51769789805`](https://github.com/SmitVadodariya/rattle/actions/runs/51769789805) (`8e86d692524f196d04bc8cb3b0b809efc3f061e3`, **ALL-GREEN**): `172 passed; 0 failed` unit (`3.19s`) + `deep_terms` `1 passed; 0 failed` (`0.20s`) + `the_project_file_first` `1 passed; 0 failed` (`0.03s`) = **`174 passed, 0 failed`** (`0` warnings).
- **Linux (`x86_64-unknown-linux-gnu`):**
  - `agda2antt` re-run on `74ea28e08`: `174` unit + `1` `deep_terms` + `1` `the_project_file_first` = `176 passed, 0 failed`.
  - `cargo clippy -p antt-judge -p antt-elab -p agda2antt --all-targets -- -D warnings`: exit `0`.

## Notes

- Earlier failure baseline from `REPORT.md` prior to these fixes: `161/11` on Windows (`ERROR_INVALID_NAME (123)`, `os error 193`, `PermissionsExt`, CRLF mismatches).
- Please coordinate `portable_override.rs` with whatever final naming convention PR `#49` adopts for `pushout_iso*.antt`.
