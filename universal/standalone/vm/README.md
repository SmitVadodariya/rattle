# Local VM run for the verified compiler

Status at checkpoint 096 on 20 December 2026 — prepared, **NOT_TESTED** end to end. The free workspace failed admission. No cloud account, paid runner, new workflow or remote provisioning is involved.

## Run on an existing machine

Use a dedicated x86-64 host with local [Multipass](https://documentation.ubuntu.com/multipass/latest/reference/command-line-interface/launch/) installed, virtualization enabled, AVX2 visible in the guest, enough physical RAM for a **64 GiB guest plus the host**, and room for a 180 GiB virtual disk. Choose a fresh disposable guest with no personal files, mounted host folders, credentials or agents. The run downloads public dependencies. The guest is the isolation boundary for the bootstrap. Like the upstream faithful-build example, this does not defend the checker inside the guest against a malicious prior compiler.

From this directory in a checkout of universal/independent-research, run one of the following commands. The first uses the previously accepted ZIP and avoids a full compiler bootstrap. The second builds from pinned source if the artifact is unavailable. Run from a persistent terminal with host sleep disabled.

~~~sh
bash launch.sh /absolute/path/Rattle-Stage5-17356074679.zip
# Alternatively, from source only
bash launch.sh
~~~

The launcher creates a new Ubuntu 24.04 guest named rattle-recheck and refuses to reuse one. It copies only the runner scripts and optional ZIP. The guest installs public build packages, verifies the [Bazelisk release](https://github.com/bazelbuild/bazelisk/releases/tag/v1.31.0) by SHA-256 and uses the pinned checkout's Bazel 9.3.1 and Rust nightly 2026-08-15. Ubuntu package versions follow the guest image and repositories. The source anchor is [3237c149](https://github.com/SmitVadodariya/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56). The ZIP must have provider SHA-256 296aadda92b9371d75bcb51f642f4d8d1b000f59680c35b117fb8852aeb4c497. The script also checks the extracted compiler digest.

## Memory and time

The [upstream recheck guide](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/recheck/README.md) estimates about 41 GB and 35 minutes on 16 cores for the final dual-kernel step alone. Budget hours for preceding builds. These figures are upstream estimates. No measured peak for this VM exists yet. The script uses four checker workers and two concurrent Bazel jobs. It keeps both kernels and the upstream logical memory limits intact.

Run `bash proof.sh preflight` inside the guest. The default policy requires 48 GiB available after visible cgroup limits, unlimited virtual address space, AVX2, and 100 GiB of free disk for setup. Rechecks require 20 GiB of remaining disk. These are conservative admission targets, not measured minimums. A VM cannot create physical RAM.

An **experimental** alternative for an existing dedicated Ubuntu guest with less RAM is to supply 32 GiB RAM and at least 32 GiB of already configured, private SSD-backed swap. Copy guest.sh, proof.sh, preflight.py and tests.sh into a clean guest directory. Optionally place the ZIP at ~/17356074679.zip. In that directory run the following as a non-root user with sudo for package setup.

~~~sh
export ALLOW_GUEST_SWAP=1
bash proof.sh preflight
bash guest.sh
bash proof.sh tests
~~~

This path requires at least 26 GiB available RAM and 56 GiB combined available RAM and free swap. Re-export the variable on resume. It neither allocates swap nor modifies host memory settings. Paging may be slow or lead to an out-of-memory failure. No success on this path is claimed. Never count a sparse disk or an unbacked reservation as memory.

## Acceptance, recovery and remaining suites

The [runner](proof.sh) builds the verified target, records the upstream dependency order with the verdict last, generates the independent listing and its MIR, and hashes the cache files and inputs. It runs the unmodified recheck with KERNEL=both, MIR and LISTING. A usable result requires exit zero, the upstream MIR and source comparisons, two no-axiom lines, a nonempty cut MIR, unchanged input manifest and a nonempty assembled executable. The statement concerns compiler/cli/verified under the upstream assumptions. It does not prove the Stage 5 CLI image or the whole front end.

Results are retained in ~/rattle-vm/results inside the guest. Inspect session.log, phase logs and GNU time reports, especially recheck.time for peak RSS. Each recheck uses a fresh check.* directory. Only a completed recheck writes accepted.sha256. Compare that manifest and inputs.sha256, read final.listing and retain the exact run directory and environment before reporting acceptance. These local manifests detect changes relative to recorded inputs. They are not independently signed attestations.

~~~sh
multipass exec rattle-recheck -- tail -40 /home/ubuntu/rattle-vm/results/session.log
multipass exec rattle-recheck -- bash /home/ubuntu/runner/proof.sh resume
multipass exec rattle-recheck -- bash /home/ubuntu/runner/proof.sh tests
~~~

Resume only after an interrupted run has ended. A lock prevents overlap. The runner reuses hashed bootstrap, listing and sealed cache inputs. If inputs changed, preserve the failed evidence and start a clean guest. Do not remove valid checkpoints just to regenerate output. After a setup failure before the workspace exists, rerun guest.sh inside the guest. No VM is deleted automatically.

The [test driver](tests.sh) separately attempts seven explicit loopback targets inside the Linux Bazel sandbox, both foreign-image variants, and four processor-specific cases only with the required guest CPU features. It also requests the upstream wildcard and compiler proof suites. A missing AVX-512 feature or failed suite causes a nonzero aggregate result. An upstream wildcard run can omit manual targets. Check each log before claiming coverage. Native RV64, Windows and cross-platform runtime work need their own hosts and are outside this x86-64 VM run.

For offline runner checks use `python3 -B selftest.py -v`. The tests validate admission decisions, cgroup bounds, shell syntax and cache changes. They do not run a compiler or kernel.
