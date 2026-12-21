# K32 · Nominal Option<u8> geometry under the explicit wasm32 model

The [unmodified upstream AnTT checker](https://github.com/SmitVadodariya/rattle/actions/runs/50849774933) accepted 24 definitional equalities computed by the original Rattle `layout_of`/`shape_of` semantics, from the authentic Core declaration and K30's actual `variants::change` source formal. The checker reported **39 declarations admitted, 0 rejected, 0 holes**, with no positive result reused from cache; it elaborated 64 imported modules. The positive check used 130,504 KiB peak resident set and took 3.07 seconds. This cost excludes compilation of AnTT. Native nat/char/string extensions were enabled as recorded, and the emitted environment is explicitly scoped.

| | Original x86-64 | Explicit K5 wasm32 |
|---|---:|---:|
| `Option<u8>` size / alignment | 2 / 1 | 2 / 1 |
| Tag offset / bytes | 0 / 1 | 0 / 1 |
| None / Some tags | 0 / 1 | 0 / 1 |
| Some payload offset | 1 | 1 |
| Non-null pointer size / alignment | 8 / 8 | 4 / 4 |

The proven queries also check absence of tag 2, no payload in None, no second field in Some. *Equal enum bytes do not imply equal pointer ABI*. Three negative checks individually moved the payload to the tag, changed Some's tag to None's, or substituted an 8-byte wasm pointer. Each was rejected for the cited type mismatch.

The generator first reproduces pinned K5 declarations from two original compiler artifacts and matches the exact K5 source; it checks the K30 artifact and original source hashes, actual callee formal, nominal ItemId and generic argument before constructing each query. This is a **bounded formal layout result for an explicitly chosen target**, not a production Wasm backend, an emitted executable, a generic reference guarantee or the full compiler proof. The [initial run](https://github.com/SmitVadodariya/rattle/actions/runs/50848608382) did not pass: its variant queries lacked the Option bind import. The accepted correction did not alter the numeric assertions.

Artifact `17458522604` (10509 bytes), SHA-256 `96f0f6e679d5cfaaafe083896a087ca6bb571aac2f499209b5ff0cd3e8c11784`, [exact ZIP transport](option-geometry.zip.b64). Run `python3 replay.py option-geometry.zip.b64` here to check the downloaded evidence and named positive/negative conclusions. [Generator](../../k32/emit.py), [upstream formal layout](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/logic/semantics/language/src/Layout.antt).
