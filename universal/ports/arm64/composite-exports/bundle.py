"""Emit a bounded, deterministic set of separately validated AArch64 exports."""
import json
import sys
from pathlib import Path

ARM = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ARM / "checked-array-native"), str(ARM / "p1-record-loop-native")]
import emit_array
import emit_p1


def build(inputs, layouts):
    if not 1 <= len(inputs) <= 2:
        raise ValueError("one or two typed inputs required")
    if set(layouts) != {"array", "record"}:
        raise ValueError("expected both native geometry measurements")
    exports = {}
    for raw in inputs:
        header = raw.partition(b"\n")[0].split(b"\t")
        if b"parameters=[Usize, Int(U32)]" in header:
            symbol = "rattle_checked_array"
            asm = emit_array.lower(emit_array.admit(raw, layouts["array"]))
        elif b"parameters=[Int(U32), Int(U32)]" in header:
            symbol = "rattle_composed"
            asm = emit_p1.emit(emit_p1.admit(raw, layouts["record"]))
        else:
            raise ValueError("unsupported typed header")
        if symbol in exports:
            raise ValueError("duplicate export: " + symbol)
        exports[symbol] = asm
    return "\n".join(exports[symbol] for symbol in sorted(exports))


def main(args):
    if len(args) not in (3, 4):
        raise ValueError("usage: bundle.py GEOMETRY.json OUT.S INPUT.mir.txt [INPUT2.mir.txt]")
    geometry, out, *inputs = map(Path, args)
    # No output file is opened before the entire bundle has been validated.
    payload = build([path.read_bytes() for path in inputs], json.loads(geometry.read_bytes()))
    with out.open("x", encoding="ascii") as handle:
        handle.write(payload)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (ValueError, OSError) as exc:
        print("not emitted:", exc, file=sys.stderr)
        sys.exit(2)
