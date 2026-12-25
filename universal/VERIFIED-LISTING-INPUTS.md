# Independent listing/MIR preparation lane

This executes a previously unfinished prerequisite of the full `compiler_satisfies_claim` recheck on the standard public GitHub Linux runner. The program and AnTT sources are pinned to `3237c1496bb7566637d2bacf51c67d8c984d4e56`; the original claim already passed the narrow source-claim gate on `ea3a659aab2dadb7a129ecf9a72f9f1bac9e6ca2`. The Stage 5 fixed-point compiler is **not** substituted for the independent listing executable.

1. Run upstream `build_antt` and generated-source functions. Hash all three generated inputs and the real AnTT binary.
2. Run upstream `bootstrap/recheck/listing.sh build/listing` (reference-produced executable). Native x86-64 ELF, no dynamic interpreter; preserve output and manifest on success. Two workers, no proof/semantic changes, bounded 280-minute phase.
3. Use upstream `mir.sh` on **compiler/cli/verified**, using that listing with an isolated no-network executor and a single MIR thread. Check the artifact's default type-depth field and save the MIR, checksum, command logs and timing.
4. Keep any listing work left by failure as explicitly **UNVALIDATED** bounded evidence. The upstream stage0 restart mechanism uses the same WORK contents only with unchanged source; a future restart must revalidate the archive and exact ordered source-input fingerprint before considering reuse. No large artifact is retained if its bounded archive is infeasible.

An upstream stage0 note says resolving `std` names may need 17 GB irrespective of JOB_MEMORY; a smaller host may fail. Record this rather than removing resource limits or picking a trusted alternative compiler. This experiment does not launch the 17,000 MB verdict build or ~41 GB dual-kernel combined proof. The canonical verdict cache chain, final two no-logical-axiom requirements, independent comparison of source specs/MIR and final native assembly are still required. A produced MIR is an unverified input, not proof. There is no upstream certified resume midway through the final checker; a checkpoint is for input preparation only.

The CI workflow retains no secrets, uses an exact source checkout and bounded time, and keeps main and the Windows candidate unchanged. It does not enable paid compute or contact upstream maintainers.
