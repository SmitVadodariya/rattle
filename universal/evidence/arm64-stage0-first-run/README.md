# Stage 0 native host: accepted CLI/table gates, parser not yet accepted

Running the original pin `56356456f12199c362388f7c77c9c5bc23710d55` on native GitHub standard Linux AArch64 and Linux x86-64 built stock locked AnTT for each host, using the pinned nightly and the fast no-LTO release profile. Each actual executable ran the upstream Rattle bootstrap's table generator from checked-out sources. The job also passed the unmodified reference mounts check, but failed later: neither host admitted the parser harness's `verdict`. The GitHub workflow is red and its comparator skipped. This archive accepts only the earlier stages that genuinely ran: two native CLI builds, the table generation, and a separate bytewise comparison of the downloaded receipts.

| Measurement | Native AArch64 | Native x86-64 |
| --- | --- | --- |
| Runner | ubuntu-24.04-arm / GNU Linux AArch64 | ubuntu-24.04 / GNU Linux x86-64 |
| CLI digest | `77d2f7a123139549657500837f55e57abcb2b163d6a03720e7ba6911c575f195` | `3d5c21d4ba1a5e2df87ef8ae079440758a4db582da4f9adff4f8f4c454bdf356` |
| Cargo build wall time | 10:01.73 | 9:58.14 |
| Build peak RSS | 5,223,300 KiB | 5,233,536 KiB |
| Generator peak RSS | 212,056 KiB | 221,556 KiB |
| Raw receipt ZIP | 18,666 bytes; Actions artifact 17458864832 | 18,686 bytes; Actions artifact 17458793041 |

The generated Rattle source (including the common header) is **332,271 bytes** on both hosts, SHA-256 `2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5`. The listing is **x86 target data**, generated *on* real ARM64 by native AnTT; this is not ARM64 code generation, the upstream patched-musl bootstrap executable, full source-to-MIR parity, self-hosting, or a compiler proof. Neither raw receipt includes an executable binary; native ELF headers, executable digests and timed tool runs are included.

- Native jobs: [AArch64](https://github.com/SmitVadodariya/rattle/actions/runs/50849638030/job/156942942613), [x86-64](https://github.com/SmitVadodariya/rattle/actions/runs/50849638030/job/156942943189).
- The corrected harness imports the explicit list constructors required by AnTT; [rerun](https://github.com/SmitVadodariya/rattle/actions/runs/50851389653), exact source ref `7519245776094bbb1fed2370977ec7e333b882de`. This is an in-progress candidate, not evidence of a parser pass.
- Independent readback: `python3 check.py stage0-aarch64.zip stage0-x86_64.zip`. The ZIP files are unchanged GitHub artifacts and the checker does not execute archived code.
