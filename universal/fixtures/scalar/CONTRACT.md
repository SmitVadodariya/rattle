# Scalar contract candidate

## Execution evidence · 20 December 2026

[080](../../evidence/080-compiler.txt) built the unchanged Rust-dialect [main](src/main.rt) with the real standard library using Stages 1–3. All five native runs and the Stage 3 MIR interpreter reproduced 65,585 rows and 704,099 bytes exactly. See the [replay instructions](../../standalone/README.md) for the Stage 1 library inputs. Execution checks the IO fixture. The total arithmetic function below carries its own separate proof obligation.

## Arithmetic contract

Upstream guide: rattle/docs/GUIDE.md, sections Contracts and Operators need proofs. Natural-number models, % notation, result equality, total functions, and wrapping_add are documented. The [unsigned macro table](../../../rattle/library/core/src/num/unsigned.rt) maps u32 to At32. [At32](../../../rattle/library/core/specs/Numbers/Int.antt) evaluates the clause at width 32. The [wrapping_add and wrapping_mul clauses](../../../rattle/library/core/src/num/unsigned/arithmetic.rt) reduce the natural sum and product modulo 2^32. The [SIMD specification](../../../rattle/library/core/specs/Numbers/Simd.antt) defines the same operations on an unsigned 32-bit lane.

Substitution gives the exact left side of [scalar32](../../proofs/scalar/src/Lib.antt). The theorem proves the final reduction is sufficient. Run python3 universal/evidence/057-contract.py from the root to check the pinned sources and six mutations. This is a textual consistency check. The compiler must still elaborate the clauses, generate the obligations and discharge them for the actual function. The tested Rust-dialect fixture contains no ensures clause.

Mathematical specification for a,b in [0,2^32): result = ((a+b)*b) mod 2^32. Let M=2^32, a+b=qM+r, 0<=r<M. Then (a+b)b=qMb+rb, hence both have the same residue modulo M. Distributivity gives ab+b^2. This is an elementary mathematical argument, not an AnTT checker verdict.

Candidate plain-Rattle function (not compiled):

    #[total]
    pub fn scalar(a: u32, b: u32) -> u32
        ensures { result ≡ ((a + b) * b) % 4294967296 }
    {
        a.wrapping_add(b).wrapping_mul(b)
    }

Keep the IO harness separate from the total function. Do not claim totality of println-based main. Check the exact prelude operator syntax and library contracts before adopting this candidate. No new axioms permitted. Record compiler version, MIR, proof goals, verdict and executable digest. Compare output using 040-compare-scalar.cjs. Independent recheck must use eligible claims and both kernels where supported; resource aborts and upstream trust assumptions remain.

Acceptance: successful actual Rattle build, exact output match, checked contract, independent recheck evidence. These are separate gates. No gate has been satisfied merely by this document.
