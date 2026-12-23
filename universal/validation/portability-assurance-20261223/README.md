# Portability assurance review: December 23, 2026
Source under test: `0cc1c6e5dd5f5d5f000fd465bf9b263d3626aaaa`. This is an isolated review branch, not a mainline release. No proof resource ceiling, package assertion, public acceptance rule or assertion was relaxed here.

## Independent kernel verdicts
The ordinary elaborator and the independent kernel replay answer different questions. In an isolated cache produced solely by the generated call-table project, the standalone `antt-core --kernel both -j 1 --allow-native-ext nat,char,string` checked **148 modules in each kernel**, returned 0, and reported no unproved axioms. In the combined nine-project-plus-Floats cache, both kernels traversed **2,363 modules**, but the unmodified command returned **1**: `Prim.Axiom.ac` (choice) and `Prim.Axiom.lem` (excluded middle) were present without proof or permission. No axioms were allowlisted to manufacture a green result. This aggregate verdict does not attribute those axioms to every individual project. Byte manifests, argument lists, stderr and returns for both cache runs are in `evidence.zip:dual-kernel/`. Neither run is a full compiler correctness proof.

## What changed
The existing Windows Judge initialization and translator repair already belong to the parent review line. This checkpoint adds their native receipts, independent Linux and Unicode checks, a pinned five-file rustfmt cleanup, and a replay program. The five changes to Rust source were produced by the project's actual rustfmt; the original formatting check failed and the corrected copy passed. Separate semantic outcomes below are for the exact parent commit or its named predecessor, not a newly run Windows CI for the formatting-only child.

| Gate | Verified outcome | Limit |
|---|---|---|
| Windows Judge | [Native Windows run](https://github.com/SmitVadodariya/rattle/actions/runs/51234103922): 31/32; corresponding Linux run: 32/32; six focused Windows admission/recovery checks passed | The 300,000-cell long-list case is still a memory refusal on Windows; 32/32 and release readiness are **not** claimed. |
| Agda translator | The original [failing native suite](https://github.com/SmitVadodariya/rattle/actions/runs/51235372932) had 169/172 passing. [Native rerun](https://github.com/SmitVadodariya/rattle/actions/runs/51236084398) passed all 172, without filters. | The repair replaces POSIX-only shell fixture peers, not translator expectations. |
| Locked generated sources | The authentic Bazel 9.3.1 rule produced 27 files: 20 locked upstream modules plus seven indexes. Independent reconstruction matches all bytes. A changed upstream file is rejected (exit 8); restored input passes (0). | No claim about arbitrary unpinned external model versions. |
| Nine call-table projects + Floats | 10/10 passed twice on x86-64 Linux, first on a pinned checkout and again from extracted inputs with an independently fresh cache. Mutating the reflexivity proof to `false` is rejected (exit 1) and restoring it passes (0). | Ordinary AnTT project checks. Per-project module and declaration counts overlap; do not sum them. |
| Unicode generator | Original check on Python 3.13.5/Unicode 15.1 passed. An independent parser agrees on all 1,112,064 Unicode scalar values and 880 ranges, with 4,174 Default_Ignorable entries. An intentionally stale table fails; regeneration restores the committed bytes. | `Allow` means this table did not flag the scalar; the rest of the lexer still applies. |
| Formatting | Pinned rustfmt 1.10.0-nightly (d453bdd8f0). Five genuine source files; `cargo fmt --all -- --check` goes 1 to 0. | No unrelated mass-formatting or new Windows native run on this child. |

### Ordinary AnTT project results (two complete runs)
| Project | Libraries | Modules | Declarations admitted | Rejected |
|---|---:|---:|---:|---:|
| linux/table | 3 | 148 | 4591 | 0 |
| linux/calls | 9 | 235 | 5891 | 0 |
| linux/host | 28 | 1191 | 21893 | 0 |
| linux/host/tests | 32 | 1250 | 22953 | 0 |
| checker/tests | 39 | 2179 | 39611 | 0 |
| generated/tests | 39 | 2177 | 39538 | 0 |
| guarantees/tests | 17 | 329 | 7429 | 0 |
| reordering/tests | 16 | 301 | 6883 | 0 |
| statements/tests | 34 | 1822 | 32484 | 0 |
| floats | 20 | 902 | 17352 | 0 |
### Reproducing the Linux checks
`evidence.zip` includes exact output/error streams (both runs), exact return codes and input digests, original publicly available Windows job archives, the 27 generated source files, the format patch with before/after digests, official Unicode tables and an independent checker. SHA256SUMS in this directory covers the ZIP; the ZIP's own manifest covers its individual members. Machine-specific paths in a few local commands/logs are normalized; their original stream digests are recorded separately. The receipt pack is private-data-free and does not include external account or billable configuration.

With Python 3.11+, Git, and a compatible Linux checker:
```sh
python3 replay.py --repo /path/to/rattle --checker /path/to/antt --work /new/scratch
```
This reconstructs 2,412 distinct canonical inputs plus 178 historical file aliases and the original project links. Each canonical source comes from its Git object at the recorded commit or from the saved generated source. Each reconstructed byte stream is verified before any checker is invoked. Both the cold baseline and the offline replay were run with `antt check -j 2`, normal cache reuse inside each ten-project sequence, and no native-extension override for Floats. `--only linux/table` gives a fast single-project smoke check; `--prepare-only` validates input reconstruction alone. The checker used for the published results has SHA-256 `281a1e1d153140bac0aa83e21c11ca1cb2f87d6332b3834584bd68cf930c3c2e`. Alternatively build AnTT from the pinned commit and pinned Rust nightly using `cargo build --locked --release -p antt`; use `--allow-rebuilt-checker` only when deliberately testing a different executable.

### Full elaborator runner
Two attempts to compile the full original elaborator lib-test harness were terminated before execution on the local 10 GiB class runner: upstream fat-LTO/one-codegen-unit and release/no-LTO/64-codegen-unit. Neither counts as passing a test. Relevant build traces are included for reproducibility. This checkpoint does not claim that all 6,384 elaborator tests passed.

### Boundaries
None of the above is the full `compiler_satisfies_claim` proof, which remains separate. The 300k-cell failure was not removed from the corpus. Higher-memory Linux diagnostics, increased ceilings, or disabling Windows assertions are not substitutes for this missing Windows result.
