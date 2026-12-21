# Branch semantic resource limit and structured scheduler admission failure

All four ZIPs here are unchanged original GitHub artifacts; the semantic success receipts are separate.

- **10 GiB whole-tree retry:** [50861876847](https://github.com/SmitVadodariya/rattle/actions/runs/50861876847), revision `63c0defccb8da669d13f8c720ed968aa49acf1d4). All three originally unresolved branch cases on both native hosts returned process status **3** with zero observation bytes and the explicit 10 GiB resource-limit message. The four earlier completed cases were not re-run. Native work max RSS values are preserved in the raw per-case receipts and readback. This wasn't a wrong semantic value.
- **First structured-frame driver:** [50863324827](https://github.com/SmitVadodariya/rattle/actions/runs/50863324827), revision `3f32bba14223b6117b2de60b5bd874570efdc613`. AnTT did not admit one untyped local continuation in the wrapper; seven case invocations each exited **2** with zero observations. The stderr reports the precise error and dependent declarations, not a Rattle semantic rejection. The following source revision explicitly types that continuation; it is independently verified in its own run.
- Native archive IDs in filename order: ten-gib-aarch64 17463759929, ten-gib-x86_64 17465250672, untyped-continuation-aarch64 17463898232, untyped-continuation-x86_64 17465306574. The raw ZIPs save original input source and exact MIR, checker modules, expected results, runtime commands and logs, process exit codes and native platform receipts.

Run `python3 check.py` in this directory to verify the raw receipt bytes and failure boundaries without running the programs. Do not substitute repaired or regenerated output for these original failures.
