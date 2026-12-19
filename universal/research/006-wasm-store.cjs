const assert=require('node:assert/strict');
const sec=(id,b)=>[id,b.length,...b];
const body=b=>[b.length+2,0,...b,11];
const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,
...sec(1,[2,96,2,127,127,0,96,1,127,1,127]),
...sec(3,[2,0,1]),...sec(5,[1,1,1,2]),
...sec(7,[3,1,115,0,0,1,103,0,1,1,109,2,0]),
...sec(10,[2,...body([32,0,32,1,54,2,0]),...body([32,0,64,0])])]);
const {s,g,m}=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
let stores=0,traps=0,growth=0;
function check(a,v){const b=new Uint8Array(m.buffer);if(a<0||a+4>b.length){const before=b.slice();assert.throws(()=>s(a,v),WebAssembly.RuntimeError);assert.deepEqual(b,before);traps++;return;}const prev=a?b[a-1]:null,next=a+4<b.length?b[a+4]:null;s(a,v);for(let j=0;j<4;j++)assert.equal(b[a+j],Number((BigInt.asUintN(32,BigInt(v))>>BigInt(8*j))&255n));if(a)assert.equal(b[a-1],prev);if(next!==null)assert.equal(b[a+4],next);stores++;}
for(let a=0;a<65536;a++)check(a,Math.imul(a,0x9e3779b1));
for(const a of [-1,-4,65536,2147483648,4294967295])check(a,123);
const old=new Uint8Array(m.buffer).slice();assert.equal(g(1),1);growth++;assert.equal(m.buffer.byteLength,131072);assert.deepEqual(new Uint8Array(m.buffer).slice(0,65536),old);assert.ok(new Uint8Array(m.buffer).slice(65536).every(x=>x===0));
for(let a=65532;a<131072;a++)check(a,Math.imul(a,0x9e3779b1));
assert.equal(g(1),-1);growth++;assert.equal(g(0),2);growth++;assert.equal(m.buffer.byteLength,131072);
console.log({stores,traps,growth,total:stores+traps+growth});
