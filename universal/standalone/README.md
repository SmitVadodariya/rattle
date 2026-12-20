# Independent Rattle experiments 058–096

## Local VM proof and remaining suites · 096

[Run guide](vm/README.md) · [Guest driver](vm/proof.sh) · [Admission checks](vm/preflight.py) · [Offline results](../evidence/096-preflight.txt)

Use a disposable Ubuntu x86-64 guest with AVX2 and 64 GiB RAM. A lower-memory guest with sufficient existing swap is an unmeasured opt-in experiment. No cloud resources are provisioned. The guest driver preserves the upstream dual-kernel checks and assembly and records phase logs. The separate test driver requests the 11 direct exclusions from 094, two foreign cases from 095 and broader upstream suites. No guest result is claimed.

## Generated cases and additional diagnostics · 095

Run `python3 -B universal/standalone/stage5_generated.py ARCHIVES` with the 089 ZIPs and 094 prerequisites. The [driver](stage5_generated.py) reads the pinned BUILD syntax in the selected directories using a limited expression evaluator. It expands program_test comprehensions and both direct and generated errors_test declarations. The heap cases keep their specified address-space limits. Expected aborts and stack overflows are compared to the upstream status values. Native programs use unproved linking. The two assuming variants require their own foreign image and axioms.

The [receipt](../evidence/095-generated.txt) includes two initial path mismatches. For nested sources the upstream runner compiles by basename from the source directory. Correcting the working directory reproduced the original stderr exactly without normalizing paths. The repeated 094 run matched its previous 73 successes and 11 exclusions.

## Stage 5 verification and upstream regressions · 089–090

From the repository root use the isolated Linux x86-64 environment below. Store the original 079 source ZIP 17317659395 and [final artifacts](https://github.com/SmitVadodariya/rattle/blob/2f43a78fe9523e4b19e00b0582d98452cf444eaa/universal/STAGE-FIVE-FIXED-POINT.md) 17356070789 and 17356074679 as ARCHIVES/ID.zip. Each test command includes verification and a clean library build.

~~~sh
python3 -B universal/standalone/stage5.py ARCHIVES
python3 -B universal/standalone/stage5_cases.py ARCHIVES --mode native --workers 4
python3 -B universal/standalone/stage5_cases.py ARCHIVES --mode mir --workers 3
~~~

[089](../evidence/089-stage5.txt) checks the ZIP pins and inventory, compares the compiler and runtime digests and shared members, executes the saved alias and unit programs and compares regenerated baseline interfaces, codegen interfaces, MIR and objects with 083. The recorded test runs reused that clean preparation. [090](stage5_cases.py) reads literal top-level program_test declarations in the selected source folders without executing BUILD files. It accepts standalone core and std dependencies, resolves .rt and .rs roots and matches stdout bytes and status. Each result records the source folder, BUILD line, test name, expected status, byte count and SHA-256 of matched stdout. MIR aborts follow the upstream outcome convention. Native linking uses --unproved. These are execution checks, without proof, constant-evaluation or stderr assertions.

The [initial 455-case run](../evidence/090-initial.txt) omitted the default test directory argument. Supplying the private /tmp as argv[1] follows tests/defs.bzl. Resolving default Rust-dialect roots added 37 cases. The [native](../evidence/090-native.txt) and [MIR](../evidence/090-mir.txt) logs list 84 direct declarations excluded before selection for special dependencies, inputs or computed fields. Another 88 selected tests disable interpretation or require input. Generated declarations and other test families fall outside this count.

## Stage 5 scalar proof, diagnostics and optimized execution · 091–093

Use the inputs listed under 089 below. The first command also needs 17331508346.zip for the original compiler logic pins.

~~~sh
python3 -B universal/standalone/check_obligations.py ARCHIVES --stage 5
python3 -B universal/standalone/stage5_errors.py ARCHIVES
python3 -B universal/standalone/stage5_optimized.py ARCHIVES
~~~

- [091](../evidence/091-proof.txt) repeats 081 with fresh logic and contracts. The theorem and typing SHA-256 values matched 083. Automatic tactics alone and multiplication by the wrong factor failed as required.
- [092](../evidence/092-errors.txt) uses the pinned tests/errors inventory. Each source is compiled by basename with core, std and linked/low dependencies. Exact stderr and return code 1 are mandatory. Each row records the source, exit status and matched stderr digest.
- [093](../evidence/093-optimized.txt) selects only optimize_too cases in the 090 slice. It builds whole programs at O3 with fallback disabled and links with --unproved. The 50 PASS records matched the corresponding native rows. SKIP lines before them refer to the same excluded declarations as 090.

## Additional Stage 5 dependencies and runtime cases · 094

Run `python3 -B universal/standalone/stage5_extra.py ARCHIVES` using the 089 inputs below. Use Linux with GCC, static libc, prlimit and the isolation dependencies. The [driver](stage5_extra.py) reads the 84 exclusions in 090, resolves local crate dependencies, compiles their interfaces and baseline objects, and links each application with --unproved. It supports literal arguments and selected environment values. The initial macro test omitted the crate prefix on --env. The corrected form passed. The quadratic input and expected output use the doubles specified by its pinned genrule.

Three tests use the declared stack or address-space limits. The [signal helper](ready_signal.c) runs in the isolated namespace, waits for its own child to emit ready and sends that child SIGTERM. Success requires the child to exit normally with status 15 and match the expected stream.

The [receipt](../evidence/094-extra.txt) preserves the failed driver probe and the corrected run. Seven loopback cases remain excluded because the isolated runner denies sockets and the host denied network namespace setup. Four processor cases remain outside this unproved baseline. Host AVX-512 flags alone cannot establish execution of the requested assembly. Generated tests, other suites and proofs are outside the denominator.

## Stage verification and compiler replay · 20 December 2026

[Stage 1 history](../evidence/078-stage-one.md) · [Job evidence](../evidence/079-results.txt) · [Pinned inputs](../evidence/079-bootstrap.json) · [Compiler results](../evidence/080-compiler.txt)

From the root of this branch, save each GitHub Actions artifact in the receipt as `ARCHIVES/<id>.zip`, preserving the outer ZIP. For example, with authenticated read access, use `gh api repos/SmitVadodariya/rattle/actions/artifacts/17331508346/zip > ARCHIVES/17331508346.zip`. Artifact retention is limited. A digest cannot restore expired bytes.

~~~sh
python3 -B universal/standalone/check_bootstrap.py ARCHIVES
python3 -B universal/standalone/check_compilers.py ARCHIVES --interpret
~~~

The first command inspects the first six ZIPs as data. The second needs all eight and executes verified artifacts. Use an isolated Linux x86-64 AVX2 test machine with user namespaces, Python 3.12, Node 24, bubblewrap and libseccomp.so.2. The [runner](isolated.py) restricts filesystem access, drops capabilities and blocks socket creation. Use only trusted inputs. The source ZIP materializes symlinks. Its Rattle and x86-model revisions match the upstream trees in the receipt. The modified top-level Windows AnTT tree is excluded.

Stage 1 lacks the combined build command. The replay recompiles the fixture and links seven sets of saved Stage 1 library products from the fourth slice of run 50542433075. That run failed later. The replay compares the products individually against a fresh Stage 3 baseline. The optional interpreter check raises the step limit to three billion. The linked programs use `--unproved`. Only the Stage 3 optimized fixture enforces `--no-fallback`. The separate profiled core comparison uses the Stage 4 job's settings.

## Generated return obligation · 081

Run `python3 -B universal/standalone/check_obligations.py ARCHIVES` on the same host with Bash. It uses the Stage 3 compiler, Stage 1 input and source ZIP. A digest-checked bootstrap script generates the call table in the temporary source directory. The script checks 37 compiler-pinned library inventories and hashes before loading all 41 logic libraries. Each replay builds fresh logic, interfaces and core contracts. A read-only procfs in the private PID namespace lets separate compiler processes identify the executable for cache reuse.

[Results](../evidence/081-obligations.txt) · [Proof](../fixtures/scalarcheck/proofs/Lib.antt) · [Scope](../fixtures/scalar/CONTRACT.md)

The proof and typing commands do not use `--unproved`. The automatic-only and wrong-factor controls must fail for the expected reasons. A successful replay covers this library relative to core contracts. A separate recheck would need the appropriate claim, MIR caches and independent checker tools.

## Local relay regression · 082

[Audit output and initial abort](../evidence/082-audit.txt) · [Original relay history](../evidence/050-windows-relay.md)

Run `python3 -B universal/standalone/relay_wait.py` to test forced timeout and wrong data. The expanded audit below uses a temporary copy of the hash-pinned 050 relay with a monotonic ten-second wait checked between spin batches. It still checks all 100,000 payloads per build and requires exact stdout. The audit fails on either timeout or stale data. The archived fixture, ordering operations and CI remain unchanged.

## Fresh baseline comparison · 083

[31 build products and stdout](../evidence/083-fresh.txt) · [Retained file hashes](../evidence/083-sha256.txt)

Run `python3 -B universal/standalone/check_fresh.py --archives ARCHIVES` to rebuild both sets from empty directories with artifact IDs 17331508346, 17352727143 and 17317659395. This is the slow path. The original experiment used per-crate commands and saved the two output directories. The final comparator ran on those directories with `--compare FIRST THIRD`, checking filenames, byte equality, digests and three output comparators. The manifest lists one copy of the matching set. It can also verify the extracted build-product backup with `sha256sum -c PATH_TO_083_SHA256_TXT` from its root. These extracted products cannot substitute for the input ZIPs.

## Balanced native input · 084

Run `python3 -B universal/standalone/check_balanced.py ARCHIVES` with the Stage 2 and Stage 3 compiler archives and source archive from 079. The [driver](check_balanced.py) combines the original scalar function with a temporary Rust-dialect main that reads 65,536 pairs of little-endian u32 values from stdin. It checks both pinned 073 Wasm outputs in binary and all three native outputs as decimal lines against the expanded polynomial. The [results](../evidence/084-balanced.txt) also show deliberate truncation by one byte. Each native driver panics on that short read. This fixed-count driver does not test trailing bytes, graceful error handling or the original 49 edge cases.

## Upstream entry-point regressions · 085

Run `python3 -B universal/standalone/check_main.py ARCHIVES` with the three compiler inputs, source ZIP and slice 4 from 079. The [driver](check_main.py) checks all 21 saved library files against 083 before compiling and linking each entry point separately for each compiler. It pins the upstream [test list](../../rattle/tests/main/BUILD.bazel). The panic expectation comes from [tests/defs.bzl](../../rattle/tests/defs.bzl). The stream checks additionally require empty stdout and empty stderr except for the exact failure diagnostic recorded in [085](../evidence/085-main.txt). The shared inputs isolate differences in compiling each test and linking it. This covers only the native baseline entry points.

## Array and example regressions · 086–087

Use the same eight pinned ZIPs and isolated host described above. Run from the repository root.

~~~sh
python3 -B universal/standalone/check_programs.py ARCHIVES
python3 -B universal/standalone/check_whole.py ARCHIVES
~~~

The [baseline driver](check_programs.py) reads the pinned tests/arrays and tests/first_programs BUILD declarations. It uses the upstream default src/main.rt and explicit root overrides, including one .rs input. It checks 15 and 26 cases respectively. All stages reuse 21 verified library products from 085. The [optimized driver](check_whole.py) instead regenerates library bodies and supplies them all to the Stage 3 whole-program optimizer. Both compare stdout byte for byte to upstream files or an empty stream. Native non-panic stderr must be empty. Panic text must contain panicked. The three baseline stderr streams must match each other exactly.

[Baseline results](../evidence/086-programs.txt) · [Optimized results](../evidence/087-whole.txt). Each row records the expected status and output after successful comparison. The last digest identifies the executable. The checks cover native execution with unproved linking. They do not run the Bazel proof or constant evaluation targets.

## Stage 3 interpreter · 088

Run `python3 -B universal/standalone/check_interpreted.py ARCHIVES` with the pinned source and Stage 3 ZIPs. The [driver](check_interpreted.py) regenerates seven sets of library interfaces, codegen interfaces and MIR and checks them against 083. It follows the upstream interpreter outcome convention for returns and aborts, then compares exact stdout. The [results](../evidence/088-interpreted.txt) retain the initial capacity failure and the three explicit upstream exclusions. The native tests still exercise those cases.

## Audit through 077 · 19 December 2026

[Research index](../RESEARCH-INDEX.md) · [Latest audit and host counters](../evidence/077-audit.txt) · [076 strict-mode test](../evidence/076-audit.txt) · [Original 068 baseline run](../evidence/069-baseline.json)

From the repository root on Linux x86-64, use Python 3.12, Node 24, Git and native GNU binutils as tested here. The first command checks the research tree and the listed source and workflow inputs. The [audit](audit.py) runs the numbered Node fixtures, replays a fresh 031 trace with 032, exercises the Python models and saved evidence, calls the 063–068 driver and includes the new mutation, export, layout and arithmetic regressions. It runs locally and creates temporary fixtures.

~~~sh
sha256sum --quiet -c universal/standalone/checkpoint.sha256
python3 -B universal/standalone/audit.py
python3 -B universal/standalone/audit.py --archives ARCHIVES --logs LOGS --gcc
~~~

- The expanded command uses the ZIPs and logs listed under 063–068 below. It also checks the 046 Rust output through three comparators and reconstructs the 18 saved cross-target runs. The archive and log options are independent. The replay executes small pinned Wasm modules from the repository. The archived ELF files remain data.
- With `--gcc`, GCC builds the 035 and relay programs at both -O0 and -O3 with pthreads and UBSan. It also builds the 073 division comparison at -O2. All C executables are temporary.
- Without both GNU cross toolchains and qemu-user, 019 and 024 are omitted and individual 033, 034 and 036 paths may print SKIP. Use `--require-targets` to make those omissions fatal. Archived output checking does not replace fresh target runs.
- The expanded run used 53 top-level script invocations, including three partial scripts. Earlier totals in 069 counted child processes separately. No measured speed ratio applies to the compiler. See the [mutation](../evidence/070-timing.json), [division](../evidence/074-verify.json) and [Linux export](../evidence/075-export.json) measurements and the reproduction commands in the research index.

The [validation fixes](../evidence/071-validation.txt), [archive replay](../evidence/072-targets.txt) and [balanced test inputs](../evidence/073-coverage.txt) are reproducible separately. A native RV64 machine with the required atomic and vector support, a sustained Windows project workload and work depending on the bootstrap owner remain outside this audit.

## 077 · Which mutations change final output?

Run `node universal/standalone/check_equivalence.cjs` from the repository root. It regenerates the ordered 009 corpus, compares its input digest with 070 and checks the [saved results](../evidence/077-witnesses.json). Use `--emit` to print the same JSON. Each witness gives the program ID, two unsigned inputs and the original and changed unsigned outputs. The checker executes both Wasm functions and independently verifies each recorded example with the BigInt interpreter.

| Classification for these 1,000 first-operation substitutions | Count | Basis |
| --- | ---: | --- |
| Different final outputs | 694 | One concrete pair per program |
| Same first result | 52 | Both operands are the same local. AND and OR are idempotent. |
| Different first results, identical final outputs under the mask analysis | 254 | Each has a concrete difference in the first operation. Later operations eliminate all possible differing bits. |

The [analysis](check_equivalence.cjs) accepts just the 009 grammar. Both functions read the same two i32 locals, differ only in the first binary opcode and have the same straight-line suffix. Every later operand is one of the two unchanged locals. These conditions matter because the analysis tracks differences in just the accumulator.

1. Partition inputs by the low five bits of each local. All 1,024 classes have fixed shift counts. For each bit position, track four possible combinations of the two local bits. Exclude combinations incompatible with the known low bits. A set bit means the two accumulators could differ there.
2. AND and OR differ only when operand bits differ. OR and XOR differ only where both are one. Signed and unsigned right shifts can differ only in sign-filled positions. For other first mutations, conservatively allow every bit.
3. In the common suffix, AND with zero or OR with one removes a possible difference at that bit. XOR preserves it. Shift the masks for shifts, including sign propagation. For addition and subtraction keep every bit from the lowest possible difference upwards. If two values agree modulo 2ᵏ they still agree modulo 2ᵏ after adding or subtracting the same value. Multiplying by a multiple of 2ʳ increases that agreement to at least k+r low bits, capped at 32. A zero low-five-bit multiplier guarantees at least five additional bits. After movement or carry, allow every compatible local-bit combination again.
4. Compute a second bound with simplified transfers. Inverse adjacent additions and subtractions cancel. Adding a disjoint bit pattern or subtracting a subset acts as XOR. A right shift followed by the matching left shift, or a left shift followed by the matching **unsigned** right shift, can only retain differences in their original positions when intervening operations are bitwise. The second bound may ignore that whole block and discards any assumed local-bit values at its end. Intersect the two conservative bounds. If the union over all input classes is zero, no differing output bit remains.

For example, in program 303 the common suffix includes `| a`, `- a`, `& b`, `& a`. The OR sets every bit in a, so subtracting a clears exactly those bits without borrowing. AND with b cannot restore them. The last AND with a returns zero for both variants.

The checker tests the bound with 64 concrete pairs per input class per program, for 65,536,000 comparisons. It fails if any concrete difference falls outside the bound or if a nonzero bound lacks a witness. This is a scope-limited bit analysis and executable cross-check. It has no independent theorem-prover verdict and says nothing about arbitrary Wasm or a Rattle compiler build.

## Replay 063–068 · 19 December 2026

[Checked source](https://github.com/SmitVadodariya/rattle/commit/038ba25c10c4895a07d70b8429b13f5dd4c83472) · [Test output, versions and digests](../evidence/063-068.txt) · [Research index](../RESEARCH-INDEX.md)

Run these from the repository root. The offline command needs Python 3.12 and Node 24 as tested. It uses no credentials, compiler build, network, workflow or privileged execution. The ELF files are treated as data. The small WebAssembly modules execute inside Node.

~~~sh
sha256sum -c universal/standalone/checkpoint.sha256
python3 universal/standalone/replay.py
~~~

The [driver](replay.py) stops at the first failing check. To repeat the original artifact comparisons, add `--archives DIR` with files named `<artifact-id>.zip`. Supply the 18 pairs in [066-abi.json](../evidence/066-abi.json) and the two ZIPs below. Each pair is recorded in the order artifact ID, byte count and SHA-256. To compare the selected output with the original Actions job logs, add `--logs DIR` with `job-<job-id>.txt` for the four [indexed jobs](../evidence/067-log-lines.json). Both options are independent. The recorded run used both. Original Actions artifacts and job logs may expire.

| Artifact | Durable copy inside evidence.tar.gz |
| --- | --- |
| 17317350031 | [50506004414](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50506004414-1) · expression-outputs-50505715449-1.zip |
| 17317997442 | [50508657209](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50508657209-1) · division-50508228622-1.zip |

## 063

**Corrected the [017 method note](../research/017-cross-loop.md).** The [014](../research/014-rv64i.cjs) RV interpreter, [016](../research/016-arm64-loop.cjs) ARM interpreter and [017](../research/017-cross-loop.cjs) harness passed. The 1,028 cases produced 3,084 runs. The ARM path already consumed fixed instruction words. Only the explanation needed repair. The earlier 20-entry checkpoint matched the [062 revision](https://github.com/SmitVadodariya/rattle/commit/f48a00808aec4a9943578bb87e74877ac4675a54).

## 064

**Checked the 056 scalar expression in the saved instructions.** The [checker](check_scalar.py) rebuilds both ELF images by inserting independently generated input pairs between the archived [prefixes and suffixes](../evidence/064-065-images.json). All three images matched the original ZIP. The [057 source checks](../evidence/057-contract.py) also passed.

The ELF reader checks the little-endian header, machine, mapped input bytes, writable output capacity and alignment. It recognizes the two setup sequences, requires 65,585 iterations and checks the back edges, increments and store widths. Iteration i reads eight bytes at input + 8i and writes four at output + 4i. With i from 0 through 65,584 the last exclusive offsets are 524,680 and 262,340. The mappings are disjoint.

The AArch64 W-register and RV64 word operations and the WebAssembly operand stack all produce the polynomial ab + b² modulo 2³². Sign extension above bit 31 cannot change the stored low word in this loop. The checker uses the actual operand fields. Wrong operands can fail even when the instruction still decodes. It rejected nine mutations for each ELF and four for WebAssembly. The saved WebAssembly code also ran again and matched all 262,340 output bytes.

The decoder covers the two specific loop shapes and the one straight-line module. It does not check the Linux syscall tails, attest hardware, or establish a general source-to-MIR or ISA refinement theorem. The 056 translator emitted the images. [Arm A64 overview](https://developer.arm.com/-/media/Files/pdf/graphics-and-multimedia/ARMv8_InstructionSetOverview.pdf) · [RV64I](https://docs.riscv.org/reference/isa/unpriv/rv64.html) · [RV multiplication](https://docs.riscv.org/reference/isa/unpriv/m-st-ext.html)

## 065

**Checked guards in WebAssembly itself.** [Direct operators and guarded modules](check_traps.cjs) use the 32 flag groups from [059](division.py). All 68,736 guarded results, including the presence bit, agreed with BigInt arithmetic and the saved 059 WebAssembly module. Both original stream hashes matched. There were 51,308 defined cases and 17,428 absent results.

| Input | Direct Wasm | Required handling in the fixture |
| --- | --- | --- |
| Divisor zero | 320 traps | Return absent before the operation |
| Signed MIN divided by −1 | 8 division traps | Strict returns absent, wrapping returns MIN, saturating returns MAX, any_nan returns absent |
| Signed MIN remainder −1 | Zero | Strict and any_nan return absent. Wrapping and saturating return zero. |
| Integer any_nan with ordinary inputs | May produce a value | Return absent |

For example, i32.rem_s on −2,147,483,648 and −1 yields zero. [Operators.antt](../../rattle/logic/semantics/language/src/Operators.antt) first requires a valid quotient for strict remainder. Across the corpus 17,104 nontrapping raw operations disagreed with the required presence or value. Eight valid modules with missing checks exposed the differences. Counts include repeated operand pairs across modes. The status bit is the experiment’s encoding of undefined behavior. [WebAssembly core specification](https://www.w3.org/TR/wasm-core-2/)

## 066

**Reconciled 46 completed ABI runs.** The [snapshot](../evidence/066-abi.json) covers runs 1–46 through [50508657209](https://github.com/SmitVadodariya/rattle/actions/runs/50508657209). The [checker](check_archive.py) matched all 30 earlier digest pins and reconstructed the checksum sidecar digest for each of 35 releases from GitHub metadata. There were 32 successful releases, the recorded failure 50476016133 and quarantines 50475599195 and 50508504789. This pass did not download every release tarball. Earlier recoveries of ZIPs from failed publication jobs remain documented in the research index.

All 18 successful native jobs had their paired ABI and ARM ZIPs available. The other three native jobs were skipped after ABI failures. No failed native job was present to recover. The two archives per successful job passed byte count and SHA-256 checks. The replay checked 2,417 member digests against the native input logs and matched the atomic and vector outputs with their expected and emulated bytes. It preserved the [original trial rows](../evidence/066-native.json) and rejected six changes to the records.

| Observed stale reads in 90 trials | Relaxed reader | Acquire reader |
| --- | ---: | ---: |
| Relaxed writer | 4 | 12 |
| Release writer | 5 | 0 |

Each cell covers 11,796,480 observations of [035](../research/035-concurrent.c). Eleven jobs recorded Neoverse-N2 and seven Neoverse-V3. A stale read is flag 1 with data 0. All outcomes were allowed by the archived 034 model. Observations share scheduling conditions, so these counts establish neither rates nor an ordering proof. No native workload was restarted.

## 067

**Reconciled platform and kernel receipts.** The [checker](check_receipts.py) matched 75 selections to the completed job logs, ignoring timestamps and surrounding whitespace. The [line index](../evidence/067-log-lines.json) includes the two missing crate diagnostics and exit 1 from [the first link attempt](https://github.com/SmitVadodariya/rattle/actions/runs/50508911024/job/155848572768). The corrected job recorded nine paired wire responses, the overflow refusal and the successful repeat. Only the proved library and probe hashes changed across the two configurations. All 22 altered transcripts failed. Offline replay checks saved evidence and the 12 earlier Windows allocation cycles. No Rust kernel or Windows workload was rebuilt here.

## 068

**Checked overlapping copies across multiple operations.** The [memory fixture](check_memory.cjs) runs the bounds checks and all three copies in Wasm. It rejects unsigned length above 16 or either address above 16 minus length, before any write. This avoids a wrapping address-plus-length check. The oracle snapshots structured bytes before each update, following [Bytes.antt](../../rattle/logic/semantics/language/src/Bytes.antt).

All 256 four-slot assignments of uninitialized, plain, block 1 and block 2 were tested with 55 legal copy triples each. Every first copy was followed by two further copies. A 4,096-step history mixed writes and copies, one successful growth and one refused growth. Including the empty endpoint copy, 46,337 copies matched. All 192 invalid calls trapped with the entire memory unchanged. Three omitted-plane mutants and two omitted-address-check mutants failed. This bounded test assumes i32 arguments and fixed tag identities. It leaves general allocation lifetimes and arbitrary histories open.

## Historical handoff after 068

The local verification pass ends at 068. Keep Stage 1 and its artifacts with the bootstrap owner. Native Linux RV64 with atomics and vectors, long-running Windows project measurements, the original standard-library fixture, generated obligations and general backend refinement remain open. The standalone checks do not promote a compiler stage.

---

## Prior checkpoint 058–062

These experiments use the public AnTT interfaces, the checked-in language semantics and independent executable models. They run without the self-hosted Stage 1 compiler. Run the commands from the repository root.

## 058 · How much memory stays allocated after closing sessions?

**071 review.** The [receipt verifier](platform.py) now checks job and revision identity, complete test counts and filters, required output, initial counters and peak order. All [12 malformed receipts](../evidence/071-validation.txt) were rejected. The original 12 measured cycles still passed.

[Run 50508606314](https://github.com/SmitVadodariya/rattle/actions/runs/50508606314) verified 71,377 exported files. Windows passed 36 library tests, 55 integration tests and one process-memory test. Linux passed 33 library tests and 56 integration tests. These totals exclude the separately filtered raw test reruns. The extra Linux door test is platform-specific. Both refiner checks passed.

The [probe](../windows/session_probe.rs) uses ordinary builds of antt-judge and antt-values as dependencies of an integration test. The oversized test-only sparse allocator from 053 is disabled in these dependencies. The initial [probe attempt](https://github.com/SmitVadodariya/rattle/actions/runs/50508076471) failed when replaying a self-contained frame on a shared connection. The corrected probe retains each kernel and opens a fresh connection for each of 64 exchanges, following the upstream cheap.rs test. The 22 kernel instances in seven batches completed 1,408 exchanges. The evaluator test creates a worker for each session and checks that it obtains room.

| Largest retained batch | Private MiB | Working set MiB | Private MiB after drop |
| --- | ---: | ---: | ---: |
| Eight judge sessions | 164.81 | 12.42 | 1.88 |
| Four evaluator sessions | 59.15 | 8.94 | 2.05 |

The starting private count was 0.82 MiB. After each of 12 drops it was at most 2.17 MiB. Each sample must fall below its live measurement and stay within 16 MiB of baseline. These values describe a single Windows runner and a small repeated equality query. A full project build, forced exhaustion and long-lived sessions with growing definitions remain outside this measurement. The [selected log](platform.json) includes private bytes, working set, peak commit and peak working set in that order.

## 059 · Integer division across targets

**073 supplement.** The original generated pairs used only even numerators and odd denominators. Fixed boundaries covered additional cases. [New results](../evidence/073-coverage.txt) cover every pair of low five bits twice per flag group plus 100 boundaries per group. All 68,736 supplemental rows matched the pinned Wasm and a fresh GCC build with UBSan.

The [source rules](../../rattle/logic/semantics/language/src/Operators.antt) first check the quotient, including for remainder. A zero divisor is undefined. Strict signed MIN divided by −1 also makes the remainder undefined. Wrapping and saturating quotients differ on that pair, with remainder zero for both. Integer any_nan yields no value. A separate status bit in the [C fixture](division.c) represents this distinction without invoking undefined C arithmetic.

[Run 50508228622](https://github.com/SmitVadodariya/rattle/actions/runs/50508228622) executed 32 groups across both widths, signedness, operations and four modes. Each group contained 100 edge pairs and 2,048 generated pairs. Of 68,736 records, 51,308 were defined and 17,428 were undefined. The host sanitizer build, WebAssembly, emulated AArch64 and RV64, and the same AArch64 ELF on native ARM yielded identical streams. The payload includes both the status and the result. Host C compilers emitted these fixtures. The experiment does not establish emitted Rattle instruction or trap behavior.

## 060 · Pointer metadata through WebAssembly copies

The [memory test](provenance.cjs) uses a real WebAssembly memory.copy and three regions for data, provenance IDs and initialization bits. It compares against structured byte records. The [language rules](../../rattle/logic/semantics/language/src/Bytes.antt) require matching provenance across the entire pointer. A complete initialized number can survive a copy even when its pointer identity is lost. An uninitialized byte also prevents a numeric read.

The test covers 32- and 64-bit widths, both byte orders, blocks, functions with generic arguments, foreign functions, tables and no provenance. Equivalent independently allocated witnesses must agree. The finite witness set leaves general type comparison and arbitrary memory histories open.

- 122,400 mixed encodings, 8,100 uninitialized encodings, 340 overlap or zero-length copies and eight bounds checks passed.
- Six mutants were rejected, including retaining just the first tag, omitting the initialization plane, merging function identities and allowing a one-byte overrun.

## 061 · Archive integrity and independent replay

**074 review.** The [updated verifier](verify.py) pins the original input order and checks all five complete output streams. It now tests the 32 altered records directly and adds five malformed-input checks. The [median time](../evidence/074-verify.json) fell from 1,269 to 337 ms over six alternating pairs on Linux x86-64.

The [first archive run](https://github.com/SmitVadodariya/rattle/actions/runs/50508504789) encountered a dangling Bytes.antt link in the sparse checkout. Its source snapshot remains quarantined. The [replacement](https://github.com/SmitVadodariya/rattle/actions/runs/50508657209) resolved the canonical file, checked its hash and archived it as regular bytes. A local readback of the ABI artifact checked 139 member digests and 63 source hashes. The release job checked the downloaded outer bundle, inner files and recovered division ZIP. The audit classified 34 previous releases as 31 successes, one recorded failure and two quarantines.

The [permanent release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50508657209-1) includes the original division ZIP inside evidence.tar.gz. The [independent verifier](verify.py) opens it in memory. It checks the quotient via the remainder identity, sign and magnitude. It checks remainders via congruence, sign and magnitude. It rejects 32 altered records covering all flag groups. The generator has 13 additional corruption checks. [Selected CI evidence](target-results.json) records the digests and release outcomes.

~~~sh
python3 universal/standalone/platform.py
python3 universal/standalone/controls.py
gh release download research-evidence-50508657209-1 --repo SmitVadodariya/rattle --pattern evidence.tar.gz --dir replay-061
tar -xzOf replay-061/evidence.tar.gz ./division-50508228622-1.zip > replay-061/division.zip
python3 universal/standalone/verify.py replay-061/division.zip
~~~

## 062 · Direct kernel checks and recovery point

[Run 50509077581](https://github.com/SmitVadodariya/rattle/actions/runs/50509077581) passed at 8d9c857a19454d05d61bdb27347c0177f36988ba. The first attempt failed to link manually. The corrected harness uses the existing locked antt-core dependency graph. Three fresh kernel pairs each accepted an empty type, rejected an invalid body and declined a truncated frame. An isolated build with the proved driver’s overflow checks disabled refused to open as required. The original checked binary then repeated its output exactly. See the [selected transcript and binary hashes](kernel-results.json). This covers specific wire examples and one build guard.

The original [20-file manifest](https://github.com/SmitVadodariya/rattle/blob/f48a00808aec4a9943578bb87e74877ac4675a54/universal/standalone/checkpoint.sha256) applies to the 062 revision. Use the current manifest above for the extended replay.
