## Native Windows receipt
[Windows Server 2025 run and log](https://github.com/SmitVadodariya/rattle/actions/runs/50448505920/job/155661036737). Git 2.56.1.windows.2 fetched upstream commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, then refused its checkout. It reported the same four paths as the separate [Linux tree inventory](01-host-and-checkout.md). A green reproduction here means the defect was observed, **not** that Windows checkout works. Git's safeguards were not disabled. This result applies to checkout only, not compilation or the target CPU.

## Reproducible next Linux command
Check out the entire `universal/baseline` branch into a fresh, disposable, trusted x86-64/AVX2 Linux machine, without tokens, customer data or cross-job caches. Install the tools in [the upstream instructions](../../rattle/README.md#building-from-source); add the pinned `x86_64-unknown-linux-musl` Rust target from `antt/`. Confirm both workspace **and** Bazel/Cargo output and temp filesystems can accommodate the build and tests.

```sh
bash universal/run-baseline.sh --check
# Only inside that prepared isolated runner, after a passing preflight:
bash universal/run-baseline.sh --run
```

The runner checks architecture, resources, expected source layout, required executables and clean checkout before launching anything. It refuses a partial checkout or already existing build tree. In a temporary, deliberately sparse checkout on our cloud machine, `--run` returned 2 before touching build outputs, correctly reporting inadequate memory, disk, missing tools and the sparse checkout. The Bash syntax check also passed. We have **not** tested its successful full-build path on an adequate host.

A successful full run captures compiler SHA-256, checks the two final optimized stage directories, compares the cat program's exact output for empty, text and binary input, runs the stack test and both large Bazel suites. Check its exit code and save the transcript it identifies. It does **not** perform the independent two-kernel recheck. For that distinct milestone see [proof boundaries](02-proof-and-skills.md) and [the upstream procedure](../../rattle/bootstrap/recheck/README.md), including its separate isolation and memory constraints.
