import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {WASI} from 'node:wasi';
const [wp,nativePath,dir,composedPath]=process.argv.slice(2);
const bytes=fs.readFileSync(nativePath);
const hash=(b)=>createHash('sha256').update(b).digest('hex');
assert.equal(hash(bytes),'9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da');
const native=bytes.toString('ascii').slice(0,-1).split('\n');
const wasm=fs.readFileSync(wp),mod=new WebAssembly.Module(wasm);
assert.deepEqual(WebAssembly.Module.imports(mod),[]);
const {memory,original_decimal_spell}=new WebAssembly.Instance(mod).exports;
const RAM=new Uint8Array(memory.buffer),pos=131072;
function spell(n,end){
 RAM.fill(0xd3,pos-1,pos+49);
 const start=original_decimal_spell(pos,end,n);
 assert.ok(0<=start&&start<end&&end<=48);
 assert.ok(RAM.subarray(pos-1,pos+start).every(x=>x===0xd3),'unexpected write before digits');
 assert.ok(RAM.subarray(pos+end,pos+49).every(x=>x===0xd3),'unexpected overwrite beyond end');
 return Buffer.from(RAM.subarray(pos+start,pos+end)).toString('ascii');
}
const U=(v)=>BigInt.asUintN(32,v);
const scalar=(a,b)=>U(U(a+b)*b);
const edge=[0n,1n,2n,0x7fffffffn,0x80000000n,0xfffffffen,0xffffffffn];
const input=[];
for(const a of edge)for(const b of edge)input.push(scalar(a,b));
let seed=39n;const next=()=>{seed=U(seed*1664525n+1013904223n);return seed;};
for(let i=0;i<65536;i++){const x=next(),y=next();input.push(scalar(x,y));}
assert.equal(input.length,native.length);
const actual=[];
for (let i=0;i<input.length;i++) {
 const d=spell(input[i],48); assert.equal(d,native[i],String(i));
 actual.push(d);
}
const actualBytes=Buffer.from(actual.join('\n')+'\n','ascii');
assert.deepEqual(actualBytes,bytes);
fs.writeFileSync(join(dir,'reconstructed-digit-lines.txt'), actualBytes);
const U64=(1n<<64n)-1n;
let edgeCount=0;
const extended=new Set([0n,1n,U64,U64-1n,10000n,9999n,2147483647n,4294967295n]);
for(let p=10n;p<=U64;p*=10n)for(const d of [-1n,0n,1n])extended.add(p+d);
let r=13243546n;
for(let i=0;i<512;i++){r=(r*6364136223846793005n+1442695040888963407n)&U64;extended.add(r);}
for(const n of extended)for(const end of [20,21,33,47,48]){assert.equal(spell(n,end),n.toString());edgeCount++;}
for(const [p,n] of [[0,20],[262120,48],[pos,19],[pos,49]])assert.throws(()=>original_decimal_spell(p,n,0n),WebAssembly.RuntimeError);
const comp=fs.readFileSync(composedPath), cm=new WebAssembly.Module(comp);
assert.deepEqual(WebAssembly.Module.imports(cm),[{module:'wasi_snapshot_preview1',name:'fd_write',kind:'function'}]);
const live=join(dir,'original-digits-through-original-writes.txt'),fd=fs.openSync(live,'wx');
try{
 const wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},stdout:fd,stderr:fd,returnOnExit:true});
 const inst=new WebAssembly.Instance(cm,wasi.getImportObject());
 wasi.initialize(inst);
 const {memory,original_decimal_spell:digits,write_directly_from_original_mir:write}=inst.exports, m=new Uint8Array(memory.buffer);
 for(const n of input){
   const start=digits(pos,48,n);
   m[pos+48]=10; // explicit composition glue, not claimed to be original Formatter/entry
   assert.equal(write(1,pos+start,49-start),0n);
 }
}finally{fs.closeSync(fd);}
assert.deepEqual(fs.readFileSync(live),bytes);
const report={composed_wasm_sha256:hash(comp),real_wasi_composed_original_digit_calls:input.length,arch:process.arch,node:process.versions.node,wasm_sha256:hash(wasm),original_040_decimal_values:actual.length,format_result_sha:hash(actualBytes),
extended_full_width_cases:edgeCount,window_bounds_negative:4,proof_scope:'original decimal digits from linked table; harness independently supplies numbers and joins lines, not original standalone 040 entry or Formatter'};
fs.writeFileSync(join(dir,'k15-lower.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
