// Standalone research fixture; not Rattle-generated code or a formal proof.
// Run: node universal/research/003-wasm-smoke.cjs
const assert = require('node:assert/strict');
let count=0, mut=0;
for(const [name,op,ref] of [['add',0x6a,(a,b)=>a+b],['sub',0x6b,(a,b)=>a-b],['mul',0x6c,(a,b)=>a*b]]) {
 const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,1,7,1,96,2,127,127,1,127,3,2,1,0,7,5,1,1,102,0,0,10,9,1,7,0,32,0,32,1,op,11]);
 const f=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.f;
 const vals=[0,1,2,127,128,255,256,65535,2147483647,2147483648,4294967295];
 for(let a=0;a<256;a++) for(let b=0;b<256;b++){
  assert.equal(BigInt(f(a,b)>>>0),BigInt.asUintN(32,ref(BigInt(a),BigInt(b))));
  count++; if(name==='add'&&f(a,b)!==a-b)mut++;
 }
 for(const a of vals)for(const b of vals){
  assert.equal(BigInt(f(a,b)>>>0),BigInt.asUintN(32,ref(BigInt(a),BigInt(b))));count++;
 }
}
assert.equal(count,196971);assert.equal(mut,65280);
console.log({count,mut});
