# Windows source export and layout checks, 19 December 2026

## 048 Windows

**075 follow-up, 19 December 2026.** A directory link with no tracked descendants could disappear from the ZIP. The [exporter](../windows/export.py) now rejects it and uses a single sorted list with binary search. The [regression](../research/048-export-test.py) also exercises nested aliases, neighboring prefixes and renames. In [12 synthetic Linux builds](075-export.json), all 4,101 exported member hashes matched in each build. Median preparation time fell from 324 to 256 ms. The earlier Windows measurements below are unchanged.

[Windows run](https://github.com/SmitVadodariya/rattle/actions/runs/50482332750) at 2b2e432aff9b7ac3481bb067e857164c0b2c67e8 passed export and Windows file verification. Cargo stopped in antt-values before checking the refiner. All 21 errors refer to the Unix implementation in [raw.rs](../../antt/crates/antt-values/src/raw.rs). A Windows allocator must preserve zero initialization, growth at a stable address, release and reuse, alignment, failure handling and concurrent access. Test these independently before relying on a Windows build.

The Linux inventory found four incompatible tracked names (con.rs, Con.antt and two paths ending in pushout_iso*.antt). Directory aliases exposed two further instances. [Export code](../windows/export.py) maps the names, adds a Rust path attribute and copies linked contents. The Windows job checked 71,338 files against the exporter manifest from 59,222 tracked paths including 1,281 links. The manifest checks transfer integrity. This does not verify AnTT import resolution after renaming, preserve live symlink behavior or repair a direct Windows Git checkout.

From a clean Linux checkout run `python3 universal/windows/export.py build source.zip`. Transfer the ZIP, source.zip.json and universal/windows Python scripts together. In a fresh Windows folder run `python universal/windows/export.py verify source.zip`, then `cargo check --locked -p antt-refiner` from snapshot/antt. The [temporary artifact](https://github.com/SmitVadodariya/rattle/actions/runs/50482332750/artifacts/17307701431) has seven-day retention. Outer ZIP SHA-256 d0d96cb965ffc9391517866eada00becf33f5635f90945156b962d4aec1518e8.

### Windows job excerpts

```text
verified 71338 files from 2b2e432aff9b7ac3481bb067e857164c0b2c67e8
error[E0425]: cannot find value `RLIMIT_AS` in crate `libc`
--> crates\antt-values\src\raw.rs:19:23
error[E0425]: cannot find value `RLIMIT_DATA` in crate `libc`
--> crates\antt-values\src\raw.rs:19:40
error[E0422]: cannot find struct, variant or union type `rlimit` in crate `libc`
--> crates\antt-values\src\raw.rs:20:31
error[E0425]: cannot find function `getrlimit` in crate `libc`
--> crates\antt-values\src\raw.rs:25:24
error[E0425]: cannot find value `MAP_PRIVATE` in crate `libc`
--> crates\antt-values\src\raw.rs:65:23
error[E0425]: cannot find value `MAP_ANON` in crate `libc`
--> crates\antt-values\src\raw.rs:65:43
error[E0425]: cannot find value `MAP_NORESERVE` in crate `libc`
--> crates\antt-values\src\raw.rs:65:60
error[E0425]: cannot find function `mmap` in crate `libc`
--> crates\antt-values\src\raw.rs:69:15
error[E0425]: cannot find value `PROT_READ` in crate `libc`
--> crates\antt-values\src\raw.rs:72:19
error[E0425]: cannot find value `PROT_WRITE` in crate `libc`
--> crates\antt-values\src\raw.rs:72:37
error[E0425]: cannot find value `MAP_FAILED` in crate `libc`
--> crates\antt-values\src\raw.rs:78:19
error[E0425]: cannot find function `munmap` in crate `libc`
--> crates\antt-values\src\raw.rs:80:24
error[E0425]: cannot find value `MAP_FAILED` in crate `libc`
--> crates\antt-values\src\raw.rs:83:17
error[E0425]: cannot find function `munmap` in crate `libc`
--> crates\antt-values\src\raw.rs:282:24
error[E0425]: cannot find function `sysconf` in crate `libc`
--> crates\antt-values\src\raw.rs:344:31
error[E0425]: cannot find value `_SC_PAGESIZE` in crate `libc`
--> crates\antt-values\src\raw.rs:344:45
error[E0425]: cannot find value `MADV_FREE` in crate `libc`
--> crates\antt-values\src\raw.rs:353:36
error[E0425]: cannot find function `madvise` in crate `libc`
--> crates\antt-values\src\raw.rs:356:40
error[E0425]: cannot find function `madvise` in crate `libc`
--> crates\antt-values\src\raw.rs:366:24
error[E0425]: cannot find function `munmap` in crate `libc`
--> crates\antt-values\src\raw.rs:395:24
error[E0425]: cannot find function `munmap` in crate `libc`
--> crates\antt-values\src\raw.rs:429:24
error: could not compile `antt-values` (lib) due to 21 previous errors
```

## 049 Layout arithmetic

**071 follow-up, 19 December 2026.** The [layout checker](../research/049-layout.py) now resolves its input from the checkout and stops when the source is absent or changed. The [regression](../standalone/check_layout.py) exercised both failures and [1,167,184 successful comparisons](071-validation.txt) from a different working directory.

[Regression run](https://github.com/SmitVadodariya/rattle/actions/runs/50482494625) at ab85e4f09e32a66043e1a2403ce9a361f62ade13. Run `python3 universal/research/048-export-test.py` and `python3 universal/research/049-layout.py` on Linux from the repository root. The second script transcribes [layout.rt](../../rattle/library/core/src/alloc/layout.rt) and compares masked rounding and saturating arithmetic against exact integer division and unbounded products. For a power-of-two alignment dividing the half-range limit, the last permitted rounded size is the limit minus the alignment. Exhaustive 4, 6 and 8 bit cases and seeded 32 and 64 bit samples gave 1,167,184 matching comparisons. These cover construction, padding, extension and repetition. They provide no runtime heap, compiler or general memory safety guarantee.

### Regression job excerpts

```text
18d9d3b84b2badf9ba7cde77ceabb8d19d31a6d4b214e9c89f722c52bda5d1e8  rattle/library/core/src/alloc/layout.rt
directory alias alias regular
directory alias other antt/crates/antt-refiner/src
tracked 8 aliases 2 exported 9
verified 9 files from 6e22602886f699b7da851f9b834edcbb44b032fa
rejected missing
rejected tamper
rejected extra
4 bits: layouts 256 pads 21 extensions 441 repetitions 336
6 bits: layouts 4096 pads 135 extensions 18225 repetitions 8640
8 bits: layouts 65536 pads 777 extensions 603729 repetitions 198912
32 bits: layouts 20276 pads 9296 extensions 51225 repetitions 50140
64 bits: layouts 20532 pads 9854 extensions 54489 repetitions 50268
```
