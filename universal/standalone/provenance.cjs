// Executable refinement test over a finite set of concrete type witnesses.
// Keep a byte, a provenance index and an initialization bit for each logical byte.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const hash = data => require('node:crypto').createHash('sha256').update(data).digest('hex');
for(const [name,pin] of Object.entries({
  Bytes:'3e3e5ddf33f4cbb372418d627a952cb63cec1127f5c934cd1c967f4036439e5d',
  Types:'39513da0e95a80d948e0edfff9d9c2f4a5a158a2860743ab711514a2e31765ad',
  Value:'12ea9693866ff8f83d33eb194050c57bb19e7d0ef47cbceb68301a9ec304d27c'
})) assert.equal(hash(fs.readFileSync('rattle/logic/semantics/language/src/'+name+'.antt')),pin);

// A one-page memory and copy(dst,src,n) implemented with bulk memory.copy.
const moduleBytes=Buffer.from(
  '0061736d01000000'+'01070160037f7f7f00'+'03020100'+'0503010001'+
  '070902016d020001630000'+'0a0e010c00200020012002fc0a00000b','hex');
const {m,c}=new WebAssembly.Instance(new WebAssembly.Module(moduleBytes)).exports;
const mem = new Uint8Array(m.buffer);
const capacity=128;
function copy(dst,src,n) {
  // Preflight every plane before the first write. Do not rely on i32 truncation.
  if (![dst,src,n].every(x=>Number.isSafeInteger(x)&&x>=0) ||
      src+n>capacity || dst+n>capacity) throw new RangeError('logical bounds');
  for(const base of [0,capacity,2*capacity])c(base+dst,base+src,n);
}
const t=['scalar','u32'], u=['scalar','u64'], w=['witness',1,[t,u]];
const tags=[
  null, ['block',7], ['block',8],
  ['function',4096,1,[t,u]], ['function',4096,1,[u,t]],
  ['function',4096,2,[t,u]], ['function',4100,1,[t,u]],
  ['table',4096,w], ['table',4096,['witness',1,[u,t]]], ['table',4100,w],
  ['foreign',4096,1], ['foreign',4096,2], ['foreign',4100,1],
  ['function',4096,1,[['scalar','u32'],['scalar','u64']]],
  ['table',4096,['witness',1,[['scalar','u32'],['scalar','u64']]]]
];
// Intern structurally equal values, even when the source objects are distinct.
const keys=[...new Set(tags.map(x=>JSON.stringify(x)))];
function encode(i,b) {
  mem[i]=b.byte;
  mem[i+capacity]=b.init ? keys.indexOf(JSON.stringify(b.tag)) : 0;
  mem[i+2*capacity]=Number(b.init);
}
function read(start,n,le) {
  let id=mem[start+capacity], initialized=true;
  for(let i=start;i<start+n;i++){
    if(mem[capacity+i]!==id)id=0;
    if(!mem[2*capacity+i]) initialized=false;
  }
  const view=new DataView(m.buffer,start,n);
  const number=n===4?BigInt(view.getUint32(0,le)):view.getBigUint64(0,le);
  return [initialized?number:null,JSON.parse(keys[id])];
}
function reference(bytes,le) {
  const num=bytes.every(b=>b.init)?
    (le?bytes.slice().reverse():bytes).reduce((x,b)=>256n*x+BigInt(b.byte),0n):null;
  const first=bytes[0].tag;
  return [num,bytes.every(b=>b.init&&require('node:util').isDeepStrictEqual(first,b.tag))?first:null];
}
let mixes=0, invalid=0, overlaps=0, lost=0;
const digest=require('node:crypto').createHash('sha256');
function test(start,bytes,le) {
  const got=read(start,bytes.length,le), want=reference(bytes,le);
  assert.deepEqual(got,want);
  digest.update(JSON.stringify([String(got[0]),got[1]])+'\n');
}
for(const n of [4,8])for(const le of [true,false]){
  const init=(tag,i)=>({tag,init:true,byte:(i*47+37)&255});
  for(const a of tags)for(const b of tags){
    const left=Array.from({length:n},(_,i)=>init(a,i));
    const right=Array.from({length:n},(_,i)=>init(b,i));
    left.forEach((x,i)=>encode(i,x));
    right.forEach((x,i)=>encode(16+i,x));
    for(let mask=0;mask<1<<n;mask++){
      copy(32,0,n);
      const mixed=left.map((x,i)=>{
        if(!(mask>>i&1))return x;
        copy(32+i,16+i,1);
        return right[i];
      });
      test(32,mixed,le);
      if(a && !read(32,n,le)[1]) lost++;
      mixes++;
    }
  }
  for(const tag of tags)for(let mask=1;mask<1<<n;mask++){
    const source=Array.from({length:n},(_,i)=>({...init(tag,i),init:!(mask>>i&1)}));
    source.forEach((x,i)=>encode(i,x));
    copy(48,0,n);
    test(48,source,le);
    invalid++;
  }
  for(let delta=1-n;delta<n;delta++)for(let span=0;span<=n;span++){
    const bytes=Array.from({length:3*n},(_,i)=>({...init(tags[i%tags.length],i),init:i%7!==0}));
    bytes.forEach((x,i)=>encode(i,x));
    const expected=bytes.slice();
    expected.splice(n+delta,span,...bytes.slice(n,n+span));
    copy(n+delta,n,span);
    for(let j=0;j<=2*n;j++)test(j,expected.slice(j,j+n),le);
    for(let j=0;j<3*n;j++){
      assert.equal(mem[j],expected[j].byte);
      assert.equal(mem[j+capacity],expected[j].init?keys.indexOf(JSON.stringify(expected[j].tag)):0);
      assert.equal(mem[j+2*capacity],Number(expected[j].init));
    }
    overlaps++;
  }
}
copy(capacity,capacity,0);
const before=mem.slice();
const bad=[[128,0,1],[0,128,1],[-1,0,0],[0,0,-1],[0,0,2**32],[2**32,0,1],[0,3.5,1]];
for(const args of bad){assert.throws(()=>copy(...args),RangeError);assert.deepEqual(mem,before);}
assert.throws(()=>c(65535,0,2),WebAssembly.RuntimeError);
assert.deepEqual(mem,before);
assert(lost>0);
console.log(JSON.stringify({mixes,invalid,overlaps,lost,bounds:bad.length+1,trace:digest.digest('hex')}));
