# Independent functional-validation scope

Cutoff: public `universal/independent-research` at [07bbbade](https://github.com/SmitVadodariya/rattle/tree/07bbbade47e6eb8d4cb93ab6f7f0884894d52ccc/universal/research), through milestone 040. Includes 39 public tracked research files (35 runnable scripts/programs and four notes), plus related historical CI/output evidence. Pre-reviewed scope: arithmetic, calling and memory semantics, test-only allocation and concurrency models, vector tails and compiler portability. Side channels, vulnerabilities, cryptanalysis, private attachments and unrelated project material are outside this validation.

The workflow explicitly allowlists source that was reviewed and pins that source. It does not run binaries downloaded from Releases. Historical bytes are processed as data; fresh binaries are built from the reviewed source in fresh runners. The original research branch and active bootstrap are untouched.

The acceptance matrix will distinguish fresh execution, independent oracles, documentary checks, sampled observations, known limitations and blocked work. Compiler-generated code or a checked proof is credited only with the corresponding evidence.
