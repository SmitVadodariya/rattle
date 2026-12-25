# K39 · cross-host evidence

The [native x64/ARM64 Wasm jobs and binary comparison](https://github.com/SmitVadodariya/rattle/actions/runs/51832131890) passed at [456751ef](https://github.com/SmitVadodariya/rattle/commit/456751ef992c4f7595ef2d6a37bf54bbe11efc8d). These are unchanged original Actions ZIPs.

| Host | Job | Artifact | Bytes | ZIP entries | SHA-256 |
|---|---:|---:|---:|---:|---|
| ARM64 | 160243169149 | 17866646659 | 8,837 | 18 | e3af828e542cf84197430b6796089f7a4a66f07238378c8d1660f81caa068878 |
| x86-64 | 160243168638 | 17865809546 | 35,651 | 22 | 4e5e27b1fe90f45fca60e80d116ee74e25d45e9fbc9b044b024a6044d7b6a8ba |

Both archives passed CRC checks. All 38 manifest records were verified, covering the 40 members except each manifest itself. All 16 platform-independent files matched across hosts and against the independent local replay. The x86 job also executed both original native x86 binaries and captured their return codes (27/2) and empty stdout/stderr; ARM64 runs the Wasm, not those x86 binaries.

Plain and traced binaries each ran twice. In the real correct driver, arguments were None followed by every Some(u8) in order: 257 calls, each returned encoded Some(1), and main returned 27. The independent wrong-source driver returned 2 after exactly two calls, in agreement with both original ELFs and interpreter records. Synthetic zero-iteration, first-match failure and stride-two controls returned 3, 1 and 27 with 1, 1 and 129 observed calls respectively. Five invalid source constructs were refused. Observer index bounds and reset across invocations passed.

The plain correct module SHA-256 is `c3dbccb290b5564e3be3f5ed01871f08f2df4e91847ffc4a3f9bbf0582d1d8b4`; the full dynamic observations SHA-256 is `b0234c4c44a258499f7f89c715eaa13b53095ae715e5df1eb21806a6dd49a4b8`.

**Scope:** real source-driver control flow, a sealed previously compiled K38 callee, and two exhaustive/genuine source witnesses. This is not general-purpose typed-MIR lowering, a native ARM64 compiler, or formal compiler correctness. No compiler source or main branch was modified.
