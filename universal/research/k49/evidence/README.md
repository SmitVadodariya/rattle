# K49 exact acyclic mixed-signedness Wasm graph evidence

[Candidate 5a940535b4027109714c24784d0a28698f75661e](https://github.com/SmitVadodariya/rattle/commit/5a940535b4027109714c24784d0a28698f75661e), [Run 51841090772](https://github.com/SmitVadodariya/rattle/actions/runs/51841090772). Hosted x64 job 160271787010, ARM64 job 160271786507 and compare job 160271867731 all passed. Exact plain module 1,419 bytes; observed 1,953 bytes. Newly emitted actual official typed three-node acyclic call graph: main calls both previously exact K44 leaf and distinct K48 bridge, and bridge calls leaf with true two-arg mixed signed/unsigned conversions. Native valid and official interpreter results 51/4/5 match both actual target runtime hosts.

| Original archive | Artifact | Bytes | SHA-256 | Manifest records |
|---|---:|---:|---|---:|
| [aarch64.zip](aarch64.zip) | 17869978458 | 151,635 | 6dbf3f458e205b0e29b03ec986b059e352ddb07f3e140c5ea8d529c11fb42195 | 49 |
| [x86_64.zip](x86_64.zip) | 17870191500 | 233,526 | fb57279a89e3abac62c5734cafeb9e64176b187705b98eefdc4066af211f9085 | 61 |

All 112 ZIP members and 110 manifest records independently verified. Forty-eight host-independent files byte-identical between both hosted architectures and local actual runtime; twelve x64 extra native executables/replays match local. All thirty earlier K41/K43/K45/K47 original plain/observed binaries re-emitted byte-identical. Complete actual trace records callee identity, both argument values and result, in completion order; exact 9,219 successful edges (4,610 leaf/4,609 bridge), wrong_route 2 (1/1), wrong_tail 9,218 (4,609/4,609). This is observed Wasm call trace, not native/interpreter-internal trace. Signed and unsigned input grids each exhaustively test 65,536 pairs in both plain/observed modules (actual output buffers), then 3,726 higher valid boundaries and 2,930 deliberate expected edge traps across the two helpers. Ten invalid external ABI integers trap; eight malformed graph mutations rejected (wrong known callee type, order, unknown ID, self-cycle, backedge into main, arity, generic args, invalid destination).

Original three genuine source fault packets independently trap on both Wasm hosts. Bridge cast fault records one completed leaf call before trap; leaf overflow records zero, bridge final add overflow records one completed leaf before outer trap. Official upstream interpreter labels LossyCast, leaf Overflow with three stack frames, and bridge Overflow. Raw x64 reexecution of all three unproved native fault programs returned 43 with empty stdout/stderr: **native fault equivalence FAIL**, not asserted compiler defect since faulting programs outside safe theorem preconditions. All full native/typed/official interpreter source and stacks in [K48 source receipt](../../k48/evidence/native.zip). No claim generalized graph, arbitrary recursion, arbitrary memory/witness, full compiler proof or native fault equivalence.

Key output SHA-256:
- ordinary exact Wasm 9312d8cad3ab2a88b20cae864f44a5aa448f5582a4cde1e7f69bac09007eb2c9
- observed exact Wasm 7de0fc54e57b1a0907df55d99cb0e5dc6283ba4059fc021a3f3a7c44cd3f2f9e
- leaf unsigned-grid buffer 61578170499dbbf651908292bde45bf5273a5f7f61f70bf5d65c8f4c57372102
- bridge signed-grid buffer f7857811a5cf78f912bfcc0fdc3e6acb2d34f0e6771f3ac33b4ae174252e40f2
- complete boundary inputs/results/fault labels dd2fd7f2477988bd240ce5898923026309affba0a4e2908590612160bf266a61
- all main outcome summaries 96d7f6324d15ae89f8934e189d39443edc0b129bafa0b78812df4a52c2019ea1.

Resume in fresh clean checkout: `python3 universal/research/k49/build.py evidence49`; `timeout 40s node universal/research/k49/check.cjs evidence49`. Next independent source milestone: a genuine bounded scalar recursive helper with real self-call, explicit decreasing argument and finite depth gate (or isolated fixed array storage/indexed access). Establish authentic compiler/native/interpreter and typed packets first, then independently admit that exact recursion or memory geometry with out-of-bounds/invalid progression refusal, no arbitrary graph relaxation. Main and unrelated branches untouched.
