# Scalar contract and verification status

## Execution evidence · 20 December 2026

[080](../../evidence/080-compiler.txt) built the unchanged Rust-dialect [main](src/main.rt) with the real standard library using Stages 1–3. All five native runs and the Stage 3 MIR interpreter reproduced 65,585 rows and 704,099 bytes exactly. See the [replay instructions](../../standalone/README.md) for the Stage 1 library inputs. [083](../../evidence/083-fresh.txt) then rebuilt every library from source on both Stage 1 and Stage 3. All 31 products and stdout matched. Execution checks the IO fixture. The total arithmetic function below carries its own separate proof obligation.

## Additional input coverage

[084](../../evidence/084-balanced.txt) ran the same scalar expression through a separate stdin driver. The original random loop only produced even/odd operand pairs. The 073 supplement covers all 65,536 low-byte combinations once each with independently sampled upper bits. Both dev compilers and Stage 3 O3 passed, including rejection of truncated input by panic. The original source and reference stream remain unchanged.

## Arithmetic contract

Upstream guide: rattle/docs/GUIDE.md, sections Contracts and Operators need proofs. Natural-number models, % notation, result equality, total functions, and wrapping_add are documented. The [unsigned macro table](../../../rattle/library/core/src/num/unsigned.rt) maps u32 to At32. [At32](../../../rattle/library/core/specs/Numbers/Int.antt) evaluates the clause at width 32. The [wrapping_add and wrapping_mul clauses](../../../rattle/library/core/src/num/unsigned/arithmetic.rt) reduce the natural sum and product modulo 2^32. The [SIMD specification](../../../rattle/library/core/specs/Numbers/Simd.antt) defines the same operations on an unsigned 32-bit lane.

Substitution gives the exact left side of [scalar32](../../proofs/scalar/src/Lib.antt). The theorem proves the final reduction is sufficient. Run python3 universal/evidence/057-contract.py from the root to check the pinned sources and six mutations. This is a textual consistency check. [081](../../evidence/081-obligations.txt) separately checked the compiler-generated return obligation for the plain-Rattle function. The tested Rust-dialect fixture contains no ensures clause.

Mathematical specification for a,b in [0,2^32): result = ((a+b)*b) mod 2^32. Let M=2^32, a+b=qM+r, 0<=r<M. Then (a+b)b=qMb+rb, hence both have the same residue modulo M. Distributivity gives ab+b^2. This is an elementary mathematical argument, not an AnTT checker verdict.

The [checked library](../scalarcheck/src/lib.rt) contains this function.

    #[total]
    pub fn scalar(a: u32, b: u32) -> u32
        ensures { result ≡ ((a + b) * b) % 4294967296 }
    {
        a.wrapping_add(b).wrapping_mul(b)
    }

The [AnTT proof](../scalarcheck/proofs/Lib.antt) uses the two wrapping-operation postconditions and the natural number modular multiplication lemma. Stages 3 and 5 accepted the generated return proof and typing. [091](../../evidence/091-proof.txt) reproduced both artifact digests from 083 and both rejection controls with the final compiler. Automatic tactics alone left the return goal open. Replacing the final multiplier with a made the same proof fail. The proof adds no axioms. It relies on upstream core contracts.

The IO harness and this library share an expression. The harness does not call this library. Totality of println-based main, a proof of code generation, a linked program verdict and an independent two-kernel replay remain outside this result. The pinned recheck examples cover cat and verified. Neither carries a claim for this fixture.

| Gate | Evidence |
| --- | --- |
| Native build, MIR execution and exact output | Passed in 080 for the original fixture |
| Generated return proof and typing | Passed in 081 and 091 for scalarcheck |
| Independent recheck | Open. Requires an eligible scalar claim, its supporting artifacts and both recheck kernels |
