# Experimental native Windows checkout: real `Names.Con` layout

Baseline: [7743a825](https://github.com/SmitVadodariya/rattle/commit/7743a8259596006566c379d9417a321f100b3e6f) includes the verified Rust constructor filename fix. The earlier [native checkout](https://github.com/SmitVadodariya/rattle/actions/runs/50453315894) reported exactly three offending paths; the separate [synthetic namespace check](https://github.com/SmitVadodariya/rattle/actions/runs/50453664574) did not alter the real vendored module.

This branch inlines only the complete existing `src/Names/Con.antt` body into the public `Con` namespace in its original position in `Names.antt`. The independent equality check reconstructs both original Git blobs, including nested exports, ruleset, license text and comments. No change to compiler, proof definitions, upstream or main. Two wildcard override paths are deliberately unchanged. Revert the source pair from the baseline to undo.

The workflow separately tests real Git-for-Windows checkout diagnostics and checks a consumer of the actual vendored library with the pinned Linux AnTT checker for each layout (including a missing-name control). Negative control is not counted unless the positive consumer passes. A native path count is not a Windows build or proof that a consumer typechecked. Consult the actual run before using these changes downstream.
