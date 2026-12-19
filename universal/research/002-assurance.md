# Independent assurance audit 002
Date: 2026-12-19. Documentation audit, not executed compiler verification.
Sources: [threat model](../../rattle/docs/THREAT_MODEL.md), [refinement](../../rattle/compiler/backend/refinement/README.md), [recheck](../../rattle/bootstrap/recheck/README.md). Paths relative to repository root: rattle/docs/THREAT_MODEL.md, rattle/compiler/backend/refinement/README.md, rattle/bootstrap/recheck/README.md.
## Findings
P0: trusted frontend and contract interpretation; trusted AnTT kernel/elaborator/cache; stale-cache soundness failures; foreign contracts as axioms; unverified compiler binary and build chain.
P1: resource aborts allowed by theorem; machine-model correspondence assumed; fair scheduling and host response assumptions.
P2: timing, side channels and external effects not covered.
## Independent release gate
Pin commit and tools; use fresh isolated checkout, no secrets or shared caches. Capture claims, axioms, MIR, verdicts, executable hashes, exit codes and logs. Follow upstream recheck README with KERNEL=both and sandbox restrictions. Budget at least 41 GB RAM for recheck (upstream estimate). Dual kernel theorem excludes sealing; recheck has restrictions including no async, asm fn or foreign functions. Reject unexpected axioms and record resource failures separately from proof success. Do not claim source correctness from MIR refinement.
## WASM first milestone (proposal)
Scope: wasm32 core, single-threaded integer functions, no imports, no floating point, no FFI, no WASI. Pin specification version and supported feature set. Define explicit source/target value and state relation; prove lowering of constants, locals, modular arithmetic and structured control flow; separately specify trap and divergence correspondence. Reject unsupported operations rather than silently lowering them. Validate binary encoding with independent parser and execute fixtures in independent runtimes. Later milestones: linear memory and bounds, pointer width/layout, calls and stack, host interface, concurrency. Runtime correctness is an additional assumption, not implied by module proof.
References: https://www.w3.org/TR/wasm-core/ ; https://github.com/WasmCert/WasmCert-Coq ; https://compcert.org/doc/ ; https://github.com/riscv/sail-riscv
## Acceptance evidence
Each target needs theorem statement, explicit assumptions, checked proof logs, negative tests, independent differential execution, versioned reproducible artifacts. No backend implementation or proof execution claimed here.
