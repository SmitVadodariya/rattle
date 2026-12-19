// WASM SIMD. Check byte masks and unaligned vectors against scalar values.
// v128.bitselect requires a full mask in each true lane.
'use strict';
const assert=require('node:assert/strict');
const load=offset=>[65,offset,253,0,0,0];
function make(op) {
  const body=[0,65,49,...load(1),...load(17),...op,253,11,0,0,11];
  return new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from([
    0,97,115,109,1,0,0,0,1,4,1,96,0,0,3,2,1,0,5,3,1,0,1,
    7,9,2,1,102,0,0,1,109,2,0,10,body.length+2,1,body.length,...body
  ]))).exports;
}
const pick=make([...load(33),253,82]);
const mem=Buffer.from(pick.m.buffer);
mem.fill(0xa5);
mem.fill(0xff,1,17);
mem.fill(0,17,33);
mem.fill(1,33,49);
pick.f();
assert.ok(mem.subarray(49,65).every(v=>v===1)); // 1 selects only the low bit
const ref=Buffer.from(mem);
for(let mask=0;mask<65536;mask++) {
  for(let j=0;j<16;j++) {
    const flag=mask>>j&1;
    ref[1+j]=mem[1+j]=(mask+17*j)&255;
    ref[17+j]=mem[17+j]=255-mem[1+j];
    ref[33+j]=mem[33+j]=flag?255:0;
    ref[49+j]=ref[(flag?1:17)+j];
  }
  pick.f();
  assert.deepEqual(mem,ref);
}
const add=make([253,0xae,1]); // i32x4.add
const b=Buffer.from(add.m.buffer);
for(let i=0;i<1024;i++) {
  for(let j=0;j<8;j++) b.writeInt32LE(Math.imul(i+j,0x9e3779b1),1+4*j);
  const expected=Buffer.from(b);
  for(let j=0;j<16;j+=4) expected.writeUInt32LE(
    (b.readUInt32LE(1+j)+b.readUInt32LE(17+j))>>>0,49+j);
  add.f();
  assert.deepEqual(b,expected);
}
console.log({byteMasks:65536,wrappingVectors:1024,partialMask:1});
