# Independent Rattle experiments 058–062

These experiments use the public AnTT interfaces, the checked-in language semantics and independent executable models. They run without the self-hosted Stage 1 compiler. Run the commands from the repository root.

## 058 · How much memory stays allocated after closing sessions?

[Run 50508606314](https://github.com/SmitVadodariya/rattle/actions/runs/50508606314) verified 71,377 exported files. Windows passed 36 library tests, 55 integration tests and one process-memory test. Linux passed 33 library tests and 56 integration tests. These totals exclude the separately filtered raw test reruns. The extra Linux door test is platform-specific. Both refiner checks passed.

The [probe](../windows/session_probe.rs) uses ordinary builds of antt-judge and antt-values as dependencies of an integration test. The oversized test-only sparse allocator from 053 is disabled in these dependencies. The initial [probe attempt](https://github.com/SmitVadodariya/rattle/actions/runs/50508076471) failed when replaying a self-contained frame on a shared connection. The corrected probe retains each kernel and opens a fresh connection for each of 64 exchanges, following the upstream cheap.rs test. The 22 kernel instances in seven batches completed 1,408 exchanges. The evaluator test creates a worker for each session and checks that it obtains room.

| Largest retained batch | Private MiB | Working set MiB | Private MiB after drop |
| --- | ---: | ---: | ---: |
| Eight judge sessions | 164.81 | 12.42 | 1.88 |
| Four evaluator sessions | 59.15 | 8.94 | 2.05 |

The starting private count was 0.82 MiB. After each of 12 drops it was at most 2.17 MiB. Each sample must fall below its live measurement and stay within 16 MiB of baseline. These values describe a single Windows runner and a small repeated equality query. A full project build, forced exhaustion and long-lived sessions with growing definitions remain outside this measurement. The [selected log](platform.json) includes private bytes, working set, peak commit and peak working set in that order.

## 059 · Integer division across targets

The [source rules](../../rattle/logic/semantics/language/src/Operators.antt) first check the quotient, including for remainder. A zero divisor is undefined. Strict signed MIN divided by −1 also makes the remainder undefined. Wrapping and saturating quotients differ on that pair, with remainder zero for both. Integer any_nan yields no value. A separate status bit in the [C fixture](division.c) represents this distinction without invoking undefined C arithmetic.

[Run 50508228622](https://github.com/SmitVadodariya/rattle/actions/runs/50508228622) executed 32 groups across both widths, signedness, operations and four modes. Each group contained 100 edge pairs and 2,048 generated pairs. Of 68,736 records, 51,308 were defined and 17,428 were undefined. The host sanitizer build, WebAssembly, emulated AArch64 and RV64, and the same AArch64 ELF on native ARM yielded identical streams. The payload includes both the status and the result. Host C compilers emitted these fixtures. The experiment does not establish emitted Rattle instruction or trap behavior.

## 060 · Pointer metadata through WebAssembly copies

The [memory test](provenance.cjs) uses a real WebAssembly memory.copy and three regions for data, provenance IDs and initialization bits. It compares against structured byte records. The [language rules](../../rattle/logic/semantics/language/src/Bytes.antt) require matching provenance across the entire pointer. A complete initialized number can survive a copy even when its pointer identity is lost. An uninitialized byte also prevents a numeric read.

The test covers 32- and 64-bit widths, both byte orders, blocks, functions with generic arguments, foreign functions, tables and no provenance. Equivalent independently allocated witnesses must agree. The finite witness set leaves general type comparison and arbitrary memory histories open.

- 122,400 mixed encodings, 8,100 uninitialized encodings, 340 overlap or zero-length copies and eight bounds checks passed.
- Six mutants were rejected, including retaining just the first tag, omitting the initialization plane, merging function identities and allowing a one-byte overrun.

## 061 · Archive integrity and independent replay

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

## Resume after 062

The standalone pass ends here. From the repository root run sha256sum -c universal/standalone/checkpoint.sha256 to check the 20 tracked inputs, workflows, reports and handoff files. The original division ZIP is in the permanent release linked above. Do not restart Stage 1 as part of this replay. Native RV64 hardware testing, large Windows workloads and general compiler refinement remain separate work. Bootstrap stages 2–5 require a verified Stage 1 executable.
