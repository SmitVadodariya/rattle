# Rattle M1: actual typed scoped record storage in WASM

The [Stage-5 source job](https://github.com/SmitVadodariya/rattle/actions/runs/50608606036/job/156159594854) generated actual MIR for the private two-u32 record fixture. The contents declare a single two-field private type (Rattle item ID `4505546818033808573`), a single `WithStorage` region rooted at l3, its non-escaping alias l4, an aggregate initialization, a field-0 update, a field-0 read, a field-1 read, and an actual scalar return. This avoids the first real array-destructuring fixture, whose MIR introduced a generic slice-splitter call and derived pointer arithmetic outside M1.

[The WASM target](https://github.com/SmitVadodariya/rattle/actions/runs/50608883459/job/156160453644) consumed the source's exact native and interpreter witness. It validated the actual type declaration, lexical root, alias types, field bounds, initialization before read and non-pointer return. It emitted **three i32 stores and two i32 loads** with aligned offsets 0 or 4, within a private logical 8-byte record. The module has no imports and only the scalar function export; one fixed WASM page is internal and inaccessible to callers. The record is fully initialized each time, and an intervening call with different data does not contaminate later state.

Independent comparison found that all 4,265 actual output lines matched native x86-64, the official MIR interpreter, and the independent oracle, **42,250 bytes** with SHA `474d9e6c142416dd4948493cbc5aee4a46d4fdfa98554b5f22315f0de5682ebf`. Five distinct malformed fixtures refused before emission: uninitialized field access, out-of-range projection, escaped pointer, unknown root and operation outside the lifetime.

| Evidence | SHA-256 |
|---|---|
| Actual Stage-5 fixture MIR | `a7abe42cc3da573dcaacef821dfc378e3f98615e84e2ce6939b76319208c4e5a` |
| Actual typed MIR witness | `41c40358c5e49dcd364f3677f6265b0af247f5dcaabcdb01d736469fb38939b7` |
| Emitted WASM | `21e3f117dece763e20f78bfd3dced6b660fd87e2a9154d80cbaf1f795a116946` |
| [Native/interpreter source artifact 17358154162](https://github.com/SmitVadodariya/rattle/actions/runs/50608606036/artifacts/17358154162) | `b5e8a5254e4c1dacedcb723cab996772189fbada7ca071b6bbb3e002a6d6f6a9` |
| [WASM validation artifact 17359316323](https://github.com/SmitVadodariya/rattle/actions/runs/50608883459/artifacts/17359316323) | `d34040b32b8df40344483acba37a2888f2d2cd86b96e95a94ff4122acf6c5858` |

This is the small storage primitive suggested by the [actual original-040 entry audit](STAGE-FIVE-040-ENTRY-E1.md), not the full entry port or the source's native ABI layout on other targets. It does not admit arbitrary memory, dynamic indexes, exported aliases, a host-output shim, a runtime port, ARM/RV storage integration, or a checked refinement proof.
