"""Source consistency check. No Rust expansion, Rattle elaboration or kernel invocation."""
import hashlib
from pathlib import Path
import re

root = Path(__file__).resolve().parents[2]
base = root/"rattle/library/core"
pins = {
    "src/num/unsigned.rt": "06f5d15e3029c805518c22e8c3d893cac9df2254329fd70d735b4c00466149a5",
    "src/num/unsigned/arithmetic.rt": "88aaad5ef387b2679ff2cc0aba2bcf86198c72acc6b6e37960d59addd01e6edc",
    "specs/Numbers/Int.antt": "fb8eb0eeaae2bddbf1bd4852680296cd1623d7079348cdd4368c7031df7a738c",
    "specs/Numbers/Simd.antt": "6efc900e3cb37c47203e36ae7f39fa7926912b56e46e56ea3785727094f43efa",
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check(table, arithmetic, ints, lanes, fixture, lib):
    row = re.findall(r"^\s*u32, i32, specs::Numbers::Int::(At\d+), (\d+), (\d+), 16;", table, re.M)
    require(row == [("At32","32","32")], "u32 row")
    require(ints.splitlines().count("At32 _ Holds = Holds 32")==1, "At32")
    require("each_unsigned!(arithmetic);" in arithmetic,"macro")
    require("u32 = unsigned 32" in lanes.splitlines(),"SIMD width")
    lane = lanes.split("unsigned bits = record {")[-1].split("}")[0]
    for op,symbol in [("add","+"),("mul","*")]:
        signature = f"pub const fn wrapping_{op}(self, other: $T) -> $T"
        require(arithmetic.count(signature)==1,signature)
        body = arithmetic.split(signature)[1].split("#[inline]")[0]
        expr = f"(self {symbol} other) % 2 ^ bits"
        require("ensures value { $at usize_bits λ bits. result ≡ "+expr+" }" in body,op)
        require("intrinsics::wrapping_"+op+"(self, other)" in body,"intrinsic")
        form = "(x + y)" if op=="add" else "x * y"
        require(f"{op} = λ x y. {form} % 2 ^ bits;" in lane,"lane "+op)
    require("fn scalar(a: u32, b: u32) -> u32 { a.wrapping_add(b).wrapping_mul(b) }"
            in " ".join(fixture.split()),"fixture")
    m = 2**int(row[0][2])
    value = f"(((a + b) % {m}) * b) % {m}"
    require(f"pub scalar32 : (a b : ℕ) → {value} ≡ ((a + b) * b) % {m}"
            in " ".join(lib.split()),"theorem")


if __name__ == "__main__":
    sources = []
    for path, pin in pins.items():
        data = (base/path).read_bytes()
        require(hashlib.sha256(data).hexdigest()==pin,path)
        sources.append(data.decode())
    for path in ["fixtures/scalar/src/main.rt","proofs/scalar/src/Lib.antt"]:
        sources.append((root/"universal"/path).read_text())
    check(*sources)
    for i, token, replacement in [(0,"At32","At16"), (1,"(self * other)","(self + other)"),
                                  (2,"Holds 32","Holds 64"), (3,"x * y %","x + y %"),
                                  (4,"wrapping_mul(b)","wrapping_mul(a)"), (5,"4294967296","4294967295")]:
        bad = sources.copy()
        bad[i] = bad[i].replace(token,replacement)
        try:
            check(*bad)
        except ValueError:
            continue
        raise ValueError("missed mutation "+token)
    print("Pinned u32 scalar and lane formulas agree with scalar32. Six source mutations rejected.")
