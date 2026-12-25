# Maintainer Notice: Windows-only `antt-process-sys` dependency in `antt-elab`

> Draft governance notice — not posted. Prepared before any merge into `main`.

---

## Why This Notice Is Required

`antt/Cargo.toml` lines 9–11 state verbatim:

```toml
# Rattle links antt's library crates, built from these files, and checks its lock against
# Cargo.lock. Tell its maintainers before changing a public item that its crates name, a dependency
# of antt-elab, a version in Cargo.lock, or what crates/antt-elab/build.rs reads.
```

*(Consistent with `REPORT.md` line 78, which cites `antt/Cargo.toml` lines 9–11 for this governance notice.)*

## Exact Change

1. **`antt/crates/antt-elab/Cargo.toml` (lines 33–37):**

   ```toml
   # Windows' stable std surface does not expose the full native handle identity.
   # This feature uses only the existing OS-boundary crate's file identity seam,
   # never its process-lifecycle API.
   [target.'cfg(windows)'.dependencies]
   antt-process-sys = { path = "../antt-process-sys", default-features = false, features = ["directory-identity"] }
   ```

   - Existing workspace crate (`antt/crates/antt-process-sys/Cargo.toml`); `directory-identity = []` adds no external dependency (`libc.workspace = true` is already in `antt-process-sys`).
   - Non-Windows targets do not gain this dependency edge in the manifest, though `build.rs` reads manifests and updates `SOURCE_STAMP_CRATES`.

2. **`antt/crates/antt-elab/src/artifact.rs` (lines 6544–6548; line `6512` in `origin/main` `3237c1496bb7566637d2bacf51c67d8c984d4e56`):**
   - `SOURCE_STAMP_CRATES` assertion updated from:
     ```text
     antt-appendvec,antt-bytes,antt-elab,antt-formats,antt-ide,antt-judge,antt-matches,antt-refiner,antt-tactics,antt-terms,antt-text,antt-tree,antt-values
     ```
     to:
     ```text
     antt-appendvec,antt-bytes,antt-elab,antt-formats,antt-ide,antt-judge,antt-matches,antt-process-sys,antt-refiner,antt-tactics,antt-terms,antt-text,antt-tree,antt-values
     ```

3. **`antt/Cargo.lock`:**
   - Adds `"antt-process-sys"` under `antt-elab` dependencies (and under `antt-meter` dependencies for Windows `memory-telemetry`).
   - Zero crate version changes in `Cargo.lock`.

4. **Unchanged:**
   - `antt/crates/antt-elab/build.rs`: `0` lines changed vs. `origin/main`.
   - `rattle/compiler/`: `0` lines changed vs. `origin/main`.

## Impact & Verification

- Because `rattle/` checks its lock against `antt/Cargo.lock` and links `antt-elab`, maintainers should confirm the `antt-process-sys` edge and updated `Cargo.lock` before any merge into `main`.
- Verified with `antt-elab` `artifact::header_tests` (`17 passed, 0 failed` on Linux, `0.81s`), `cargo check --target x86_64-pc-windows-msvc -p antt-elab --lib` (exit `0`, `0` warnings), and native Windows CI runs `51710914418`, `51729564965`, `51738612052`, and **ALL-GREEN `51769789805`** (`8e86d692524f196d04bc8cb3b0b809efc3f061e3`: `antt-process-sys --all-features` `5 passed, 0 failed, 1 ignored`, **`0` warnings**).
- Rattle Stage 1–5 bootstrap / lock verification against `antt/Cargo.lock` has **not** been run (blocked on the `32 GiB` RAM Linux host requirement).
