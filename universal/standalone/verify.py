"""Recheck the pinned 059 ZIP without executing binaries. Uses integer identities."""
import hashlib
import io
from pathlib import Path
import struct
import sys
import zipfile


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate_record(x, y, f, present, raw):
    require(0 <= f < 32, "flags")
    mod = 1 << (64 if f & 1 else 32)
    mask = mod - 1
    sign = mod // 2 if f & 2 else 0
    # Shift the sign boundary to zero after discarding the unused high bits.
    a = ((x & mask) ^ sign) - sign
    b = ((y & mask) ^ sign) - sign
    mode = f >> 3
    overflow = sign and a == -sign and b == -1
    if mode == 3 or not b or (mode == 0 and overflow):
        require((present, raw) == (0, 0), "undefined")
        return
    require(present == 1 and 0 <= raw < mod, "representation")
    result = (raw ^ sign) - sign
    if overflow:
        require(result == (0 if f & 4 else a if mode == 1 else -a-1), "overflow")
        return
    if f & 4:
        remainder = result
        require((a-result) % b == 0, "congruence")
    else:
        remainder = a - result*b
    require(abs(remainder) < abs(b) and remainder*a >= 0, "remainder sign or magnitude")


def validate(rows, stream):
    require(len(stream) == 16*len(rows), "length")
    counts = [0]*32
    for (x,y,f),(present,raw) in zip(rows, struct.iter_unpack("<QQ",stream)):
        validate_record(x,y,f,present,raw)
        counts[f] += 1
    require(counts == [2148]*32, "coverage")


def reject(check, *args):
    try:
        check(*args)
    except ValueError:
        return
    raise ValueError(f"accepted corruption in {check.__name__}")


def controls(rows, stream):
    # Every flag has 100 edge pairs at the start of its 2,148-record block.
    # Mutate the same 32 cases as the old full-prefix scans.
    positions = []
    for f in range(32):
        width = 64 if f & 1 else 32
        case = (1 << (width-1), (1 << width)-1, f) if f & 2 else (1, 2, f)
        offset = rows.index(case, f*2148, f*2148+100)
        positions.append(offset)
        present, raw = struct.unpack_from("<QQ", stream, 16*offset)
        if present:
            raw ^= 1
        else:
            present ^= 1
        reject(validate_record, *case, present, raw)
    # Exercise the complete stream path too, including a fault in the final group.
    bad = bytearray(stream)
    bad[16*positions[-1]] ^= 1
    reject(validate, rows, bad)
    reject(validate, rows, stream[:-1])
    reject(validate, rows[:-1], stream[:-16])
    reject(validate, [(0,0,32), *rows[1:]], stream)
    reject(validate_record, 1,2,0,1,1<<32)


def verify(path):
    data=path.read_bytes()
    require(digest(data)=="7f5534b14c7ea3e7de84bd486f489ca3e58cd98d83b8edb10f614dc492122245","archive")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files={k:z.read(k) for k in z.namelist()}
        require(len(files)==len(z.namelist())==16,"members")
    sums=files.pop("SHA256SUMS").decode().splitlines()
    require(sorted(sums)==sorted(digest(v)+"  "+k for k,v in files.items()),"checksums")
    require(files["revision"].decode().strip()=="94f7b797a8084ec3981fefcf7e24529551107c85","revision")
    require(digest(files["pairs.bin"])=="a2af35e7616102cec94f548ee5f578a856e502e2a05cf2a5a81ed884e32c40c9",
            "059 input order")
    rows = list(struct.iter_unpack("<QQQ",files["pairs.bin"]))
    for name in ("host", "wasm", "aarch64", "riscv64", "expected"):
        validate(rows, files[name+".bin"])
    controls(rows,files["expected.bin"])
    print("059 ZIP verified by identities, 5 streams, 32 flag groups, 32 mutations rejected")
    print("059 rejected late mutation, truncation, missing row, invalid flag and wide result")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
