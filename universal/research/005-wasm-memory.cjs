const assert=require('node:assert/strict');
// One-page memory; exported f(i32)->i32 performs i32.load with offset zero.
const moduleBytes=Uint8Array.from([0,97,115,109,1,0,0,0,1,6,1,96,1,127,1,127,3,2,1,0,5,3,1,0,1,7,11,2,1,102,0,0,3,109,101,109,2,0,10,9,1,7,0,32,0,40,2,0,11]);
const {f,mem}=new WebAssembly.Instance(new WebAssembly.Module(moduleBytes)).exports;
const bytes=new Uint8Array(mem.buffer);for(let i=0;i<bytes.length;i++)bytes[i]=(i*73+19)%256;
let passed=0,traps=0;for(let i=0;i<65536;i++){if(i+4>65536){assert.throws(()=>f(i),WebAssembly.RuntimeError);traps++;}else{let expected=0n;for(let j=0;j<4;j++)expected+=BigInt(bytes[i+j])<<(8n*BigInt(j));assert.equal(BigInt(f(i)>>>0),expected);passed++;}}
for(const i of [-1,-4,65536,2147483648,4294967295]){assert.throws(()=>f(i),WebAssembly.RuntimeError);traps++;}
// Deliberately contrast allocation policy with raw WASM, not a full MIR model.
const blocks=[{start:1024,end:1032,live:false},{start:1024,end:1032,live:true},{start:1032,end:1040,live:true}];
function allowed(id,addr,size,align){const b=blocks[id];return addr%align===0&&(size===0||!!b&&b.live&&addr>=b.start&&addr+size<=b.end);}
for(const [id,addr,expected] of [[0,1024,false],[1,1024,true],[1,1032,false],[1,1030,false],[2,1033,false]]){assert.equal(allowed(id,addr,4,4),expected);assert.doesNotThrow(()=>f(addr));}
console.log({passed,traps,total:passed+traps,allocationPolicyCases:5});
