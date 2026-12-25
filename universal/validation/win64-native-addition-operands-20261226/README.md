# Measured source of suspended native additions

[Run 51851359419](https://github.com/SmitVadodariya/rattle/actions/runs/51851359419), source `82cb9c3c45f75f6efcde2cbf595fa1ec205eb6f3`. This is an observation of the original unchanged long-list assertions, not a passing strict Windows suite. It follows the [nested execution archive](https://github.com/SmitVadodariya/rattle/tree/f5d1379db27681d9dbc1aa2c937bc04af92e698d/universal/validation/win64-nested-execute-census-20261226). Both original archive files, including fixture source, full request/response pairs, logs, observer patch and per-peak `operand-records.json`, are adjacent.

At the Windows high-water and refusal marks, **108,768 of 108,768** active native Nat additions were waiting for argument index 1 (their second operand). Every one had already obtained a nonzero immediate Nat for its first operand. Every waiting operand was an elimination with the same observed Cases node 327891. There were no omitted buckets and no outstanding addition outside operand conversion. This is not an inference from source code. The test continued to refuse: original 101 / observer 101, 31 wire frames.

Linux's longest input measured 299,999/299,999 second-operand waits (Cases 8585427); the two other inputs had 99,999 second-operand waits (Cases 8585437 and 8585457 respectively) plus one first-operand wait. 0 / 0 exits; 93 wire frames. Cases node IDs are run-local, not portable constants. The next implementation must recognize the *typed method shape*, preserve left-hand demand and fallback, and never key on names, test constants or node IDs. Memory policy and original corpus stay intact.

| File | Bytes | SHA-256 | Hashed members |
|---|---:|---|---:|
| `nest-operand-census-windows-2025-51851359419-1.zip` | 43666 | `f746417bd7ee15beb4c8bc3ee50bef34618ac01527879f27892634646fa93bb2` | 102 |
| `nest-operand-census-ubuntu-24.04-51851359419-1.zip` | 80266 | `22edc2a17bc40507154b4cdda84e608fa7f95fadc2e8ddc821758ff6bcc149f3` | 290 |
