phase=capture-original-decimal-spelling-bodies
dump() { $RUN_UNDER "$stage/wasmreader" entry "$stage/$1.mir" "$2" >"$receipt/$3.txt"; }
dump std 'std::third_party::digits::decimal::spell' spell
dump std 'std::third_party::digits::decimal::put_four' put-four
dump std 'std::third_party::digits::decimal::put_two' put-two
dump core 'core::slice::impl-RefSlice-a-T-3::len' slice-len
$RUN_UNDER "$stage/wasmreader" index "$stage/core.mir" >"$receipt/core.symbols.tsv"
$RUN_UNDER "$stage/wasmreader" index "$stage/std.mir" >"$receipt/std.symbols.tsv"
python3 - "$receipt" <<'PY'
import hashlib,json,re,struct,sys
from pathlib import Path
out=Path(sys.argv[1]);source=Path('library/std/src/third_party/digits/decimal.rt')
s=source.read_bytes()
m=re.search(rb'const PAIRS: &\[u8; 200\] = b"([^"]+)";',s);assert m
pairs=re.sub(rb'[\\\s]+',b'',m[1])
assert len(pairs)==200 and pairs==b''.join(f'{i:02d}'.encode() for i in range(100))
elf=Path('build/capsule/scalar040.elf').read_bytes()
assert hashlib.sha256(elf).hexdigest()=='aadb48601259774912ece625d386ec83333297e7bd6e14be7363e53fdacfb09a'
assert elf[:6]==b'\x7fELF\x02\x01' and elf.count(pairs)==1
off=elf.find(pairs)
phead=struct.unpack_from('<Q',elf,32)[0];size,count=struct.unpack_from('<HH',elf,54)
assert size==56
segments=[struct.unpack_from('<IIQQQQQQ',elf,phead+i*size) for i in range(count)]
seg=[p for p in segments if p[0]==1 and p[2]<=off and off+200<=p[2]+p[5]]
assert len(seg)==1 and seg[0][1]==4
(out/'pairs.raw').write_bytes(pairs)
path=seg[0][3]+off-seg[0][2]
manifest={'source_sha':hashlib.sha256(s).hexdigest(),'data_sha':hashlib.sha256(pairs).hexdigest(),'elf_offset':off,'elf_vaddr':path,'elf_segment_permission':'R','length':len(pairs)}
(out/'pairs-provenance.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest))
PY
phase=complete
