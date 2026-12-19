# First baseline receipt: host, stage zero and checkout
Research fork only. No upstream PR and no change to the compiler, its source, proofs or released binaries.

## Do not confuse these gates

- The isolated Linux machine used for the local preflight exposed x86-64/AVX2 and 9 CPUs, but only 9.7 GiB RAM, about 19 GiB workspace available and no swap. That is below the [upstream bootstrap requirement](../../rattle/README.md#building-from-source) (32 GiB RAM). Full test suites also require around 100 GB disk. We did not start the full build or claim proof completion on this host.
- To avoid a provisioning delay, [the branch's stage-zero action](https://github.com/SmitVadodariya/rattle/actions/runs/50448296786) invokes the original allocator-patched musl build of AnTT, ABI source generation and mount generator, pinned to the upstream source in the fork. Read its conclusion before treating this gate as passed. It is limited to standard free Linux runners on this public fork. No secrets, persistent checkout credentials, shared proof caches or binary artifact uploads.
- After stage zero, run the unchanged full bootstrap and [independent backend proof recheck](../../rattle/bootstrap/recheck/README.md) on suitable isolated hardware. A bootstrap fixed point establishes two equal outputs from successive compiler generations; it does not prove that a front end, specification, processor model or test suite is correct.

## Checkout-name inventory (metadata only)

Actual commit scanned: `1a563f5923758c2d2b19371f32892b506ffc424f`, from an untruncated `git ls-tree` listing in a Linux bare clone. 71,804 entries including files and directories. Eight classifier checks passed. Four entries contain a definite Win32 filename incompatibility:

| Path | Cause |
|---|---|
| `antt/crates/antt-refiner/src/con.rs` | reserved device name even with extension |
| `antt/mathlib/third_party/mathlib/src/Names/Con.antt` | same device name, different case |
| `antt/port/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt` | literal asterisk |
| `antt/third_party/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt` | literal asterisk |

No sibling-name collisions under the tool's Python casefold heuristic. This is not a complete NTFS validator, Windows checkout, build or proof: it does not simulate long paths, symlinks, normalization policies, filesystem configuration, or tool behavior. An ordinary recursive GitHub API tree response was truncated, so don't substitute it for this scan.

Run the script from the newer branch but target the exact source tree:
```sh
python3 universal/tools/windows_paths.py --self-test
python3 universal/tools/windows_paths.py 1a563f5923758c2d2b19371f32892b506ffc424f
```

**Next portability gate:** inventory imports/module names and generators before renaming either occurrence of a file; for vendored sources maintain a deterministic mapping. Validate real Windows checkout and rerun Linux baseline before claiming compatibility. These problems concern host checkout; fixing them would not cause the compiler to emit Windows binaries.
