# Native Stage 5 validation of the original milestone 040 fixture

[Build and execution job](https://github.com/SmitVadodariya/rattle/actions/runs/50603431721/job/156143326139) at [6da0cc46](https://github.com/SmitVadodariya/rattle/commit/6da0cc465ca45542d2ad9a9f2fe55afd76e5d9a3): the accepted Stage 5 compiler built the **unchanged** [040 source](https://github.com/SmitVadodariya/rattle/blob/07bbbade47e6eb8d4cb93ab6f7f0884894d52ccc/universal/fixtures/scalar/src/main.rt) with the seven pinned libraries built at Stage 5. It printed all 65,585 decimal results using that source's original `println!` calls. Exit 0, no stderr, and 704,099 stdout bytes matched an independently generated Python oracle with exact `cmp`; the pinned JavaScript comparator separately accepted actual output. The native x86-64 Linux execution used only the checked ELF in its own disconnected UID-65534 sandbox.

| Evidence | SHA-256 |
| --- | --- |
| Compiler | `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0` |
| Original 605-byte source, Git blob `7f19baf6d8986971c676b373fc33724af2e08752` | `710dbe4f7b13fa5c00193243ff2118a5b16d933024f6aff2fa1943dd6350006f` |
| Static ELF, 178,544 bytes | `aadb48601259774912ece625d386ec83333297e7bd6e14be7363e53fdacfb09a` |
| Compiler-produced MIR, 3,195 bytes | `d32f93e4d611909b1d3b660e58325ad63830408896f85f34b255e75f392eca33` |
| Actual and expected output, 704,099 bytes each | `9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da` |
| [Actions evidence ZIP 17357225773](https://github.com/SmitVadodariya/rattle/actions/runs/50603431721/artifacts/17357225773), 726,741 bytes | `5863d0601d2fee19056e1b2b02a660d8402a5202e5f332ae65abb4f2e8087861` |

The [first run](https://github.com/SmitVadodariya/rattle/actions/runs/50603326558/job/156142998534) produced exactly the same ELF bytes, but the sandbox UID could not traverse its dedicated temporary executable directory. The correction set only that directory to mode 0711. No fixture, compiler, library pins, sandbox mounts, or acceptance rules changed. Independent verification of the second ZIP repeated the source check, the exact comparison and the first/second ELF comparison.

This is functional evidence for one original stdlib program. It does not establish a program-specific refinement proof, validate the MIR semantics independently, or establish Windows, AArch64, RISC-V or WASM target support.
