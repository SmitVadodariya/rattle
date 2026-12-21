phase=capture-original-static-literal-identities
$RUN_UNDER "$stage/wasmreader" literals build/capsule/scalar040.mir >"$receipt/original040.literals.tsv"
$RUN_UNDER "$stage/wasmreader" literals "$stage/std.mir" >"$receipt/std.literals.tsv"
$RUN_UNDER "$stage/wasmreader" entry build/capsule/scalar040.mir 'scalar040::main' >"$receipt/original040.txt"
dump() { $RUN_UNDER "$stage/wasmreader" entry "$stage/$1.mir" "$2" >"$receipt/$3.txt"; }
dump std 'std::fmt::printing::output::impl-Arguments::begin' printer-begin
dump std 'std::fmt::printing::impl-Printer-2::display' printer-display
dump std 'std::fmt::numbers::impl-Display-for-u32::fmt_to' fmt-to-u32
dump std 'std::fmt::integer::show' integer-show
dump std 'std::fmt::integer::impl-Radix::digit_bits' radix-digit-bits
dump core 'core::str::from_utf8_unchecked' from-utf8
cat "$receipt/"*.literals.tsv
python3 - "$receipt" <<'PY'
import hashlib,json,sys
from pathlib import Path
d=Path(sys.argv[1])
def read(name):
 rows={}
 for l in (d/name).read_text().splitlines():
  id,stated,hexbytes=l.split('\t');assert id not in rows
  b=bytes.fromhex(hexbytes);assert len(b)==int(stated);rows[id]=b
 return rows
actual=read('original040.literals.tsv')
assert actual=={'9515739817512359595':b'','9516865717419458434':b'\n'},actual
std=read('std.literals.tsv')
assert std=={'6083512580731614347':b'','947859192230734538':b''},std
all=actual|std
(d/'literal-pool.json').write_text(json.dumps({i:{'hex':byte.hex(),'size':len(byte),'sha256':hashlib.sha256(byte).hexdigest(),'writable':False} for i,byte in all.items()},indent=2)+'\n')
PY
sha256sum "$receipt"/*.{txt,tsv,json} >"$receipt/static-and-body.sha256"
phase=complete
