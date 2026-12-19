# Report 017: cross-architecture array sum
Executed locally with Node: 1028 cases, 3084 architecture runs, zero assertion failures.
Inputs: lengths 0–256, four patterns (mixed signed integers, INT32_MIN, INT32_MAX, alternating signs).
Oracle: BigInt sum and expected complete memory buffer. WASM executes actual binary loop; RV64 executes a fixed seven-word instruction fixture; ARM64 uses a direct semantic reference loop, not a binary decoder. All three matched. WASM memory beyond fixture also checked unchanged.
This is not a compiler-generated program, native ARM/RISC-V execution, or machine-checked refinement proof.
Next: integrate report 016 binary interpreter, generalize instruction decoding, and test ABI calls.