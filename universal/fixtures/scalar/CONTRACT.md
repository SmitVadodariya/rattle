# Scalar contract candidate

Upstream guide: rattle/docs/GUIDE.md, sections Contracts and Operators need proofs. Natural-number models, % notation, result equality, total functions, and wrapping_add are documented. The exact wrapping_mul library contract and tactic discharge remain to be checked.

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
