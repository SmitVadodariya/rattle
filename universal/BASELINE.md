# Rattle Universal: baseline gate

Research fork; not production-ready. Preserve upstream license and notices. No upstream submissions while contributions are closed.

## R01 — reproduce baseline (pending execution)
Source: [upstream build instructions](../rattle/README.md). Use isolated x86-64 Linux with AVX2, 12 cores recommended, 32 GiB RAM, 100 GB disk for tests, Bash >=4.4, GNU coreutils >=8.31, GCC, rustup and Bazelisk as bazel. Network required. Bootstrap takes 4–6 hours upstream estimate. Record exact source commit, tool versions, CPU flags, memory, disk, logs and binary SHA-256. Do not share caches across trust boundaries.

```sh
cd rattle
(cd ../antt && rustup target add x86_64-unknown-linux-musl)
./bootstrap.sh
sha256sum build/rattle
 echo hello | bazel run //tests/programs/cat
bazel test //tests/runner/stack:stack_test
bazel test --define checked=off //...
bazel test //compiler:proved //compiler:verdicts
```
Follow bootstrap/recheck/README.md for independent AnTT backend proof recheck. Record exit codes, expected/actual output, and bootstrap byte equality. Tests execute unverified code; sandbox with no secrets. A successful build is not a proof of frontend correctness or real hardware equivalence.

## Ordered backlog
- R01 baseline build and independent recheck (pending)
- R02 trusted computing base and threat model audit
- R03 supplied skills audit and adoption
- R04 independent tests, proof registry, mutation and differential testing
- R05 isolate target ISA, ABI, OS and memory model interfaces after mapping actual code
- R06 WASM32 semantics and minimal verified lowering; explicit traps, memory bounds and host assumptions
- R07 RISC-V RV64 semantics and verified lowering against independent reference
- R08 ARM64 and remaining platform targets
- R09 learning lab and lessons tied to evidence

## Acceptance rules
Never label a target verified without a checked refinement theorem and explicit assumptions. Tests complement rather than replace proof. Separate host portability from output target support. Record failures and counterexamples. Keep experimental code on branches; require independent review and baseline regression evidence before merging.
