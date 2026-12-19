#!/usr/bin/env python3
"""Generate a bounded stdout witness from the already validated core-only probe."""
import hashlib
import sys
from pathlib import Path

CORE_PROBE_SHA256 = "04c491466f764d966ff07f31cd5f47ccfa0c309fef9d98243945088595d801ae"
STDOUT_IO = r"""// Write only to standard output. Declaration mirrors pinned upstream
// library/std/src/os/linux.rt; reference/src/Encoding/Lang.antt supports write.
#[system_call = "write"]
unsafe fn write(number: u32, bytes: *const u8, size: usize) -> isize;

fn emit_decimal(mut value: u32) -> bool {
    let mut digits = [0u8; 11];
    digits[10] = 10u8;
    let mut start = 10usize;
    loop {
        start = start - 1;
        digits[start] = ((value % 10u32) as u8) + 48u8;
        value = value / 10u32;
        if value == 0u32 { break; }
    }
    while start < 11usize {
        // The remaining length is positive, and this address is within digits.
        let bytes = &raw const digits[start];
        let left = 11usize - start;
        let count = unsafe { write(1u32, bytes, left) };
        if count <= 0 || (count as usize) > left { return false; }
        start = start + (count as usize);
    }
    true
}

"""

def make(root):
    s=(root/"reference/src/main.rt").read_bytes()
    if hashlib.sha256(s).hexdigest()!=CORE_PROBE_SHA256:
        raise ValueError("core-only precursor source changed")
    source=s.decode("utf-8")
    for label in (2,3):
        part=f"if x != alternative(a, {'b' if label==2 else 'seed'}) {{ return {label}; }}"
        if source.count(part)!=1:
            raise ValueError("unexpected validated probe")
        source=source.replace(part,part+"\n        if !emit_decimal(x) { return 6; }")
    source=source.replace("fn main() -> u8 {",STDOUT_IO+"fn main() -> u8 {")
    dest=root/"stdout/src/main.rt"
    dest.parent.mkdir(parents=True)
    dest.write_text(source,encoding="utf-8")
    print("Reduced stdout source sha256:",hashlib.sha256(source.encode()).hexdigest())

if __name__=="__main__":
    make(Path(sys.argv[1]))
