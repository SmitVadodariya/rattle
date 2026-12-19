'use strict';
const assert=require('node:assert/strict');
const U=x=>BigInt.asUintN(64,x);
// Reuse both instruction interpreters. Signed input words and aligned output.
const arm=require('./016-arm64-loop.cjs').run;
const rv64=require('./014-rv64i.cjs');
const code=[0x00060c63,0x0005a683,0x00d50533,0x00458593,0xfff60613,0xfe0618e3,0x00a5b023];
function rv(mem,p,n) {
  const r=Array(32).fill(0n);
  r[11]=BigInt(p); r[12]=BigInt(n);
  return rv64.run(code,r,mem,5*n+2)[10];
}
// (p:i32,n:i32)->i64; local 2 is accumulator. Actual WASM loop and memory.
const body=[1,1,126,2,64,3,64,32,1,69,13,1,32,2,32,0,52,2,0,124,33,2,32,0,65,4,106,33,0,32,1,65,1,107,33,1,12,0,11,11,32,0,32,2,55,3,0,32,2,11];
const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,1,7,1,96,2,127,127,1,126,3,2,1,0,5,3,1,0,1,7,9,2,1,102,0,0,1,109,2,0,10,body.length+2,1,body.length,...body]);
const {f,m}=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
let cases=0;for(let n=0;n<=256;n++)for(let k=0;k<4;k++){const p=4*(n%2),end=p+4*n,b=Buffer.alloc(end+8,0xa5);let sum=0n;for(let i=0;i<n;i++){const v=[Math.imul(i+1,0x9e3779b1),-2147483648,2147483647,i%2?-1:1][k];b.writeInt32LE(v,p+4*i);sum+=BigInt(v);}const expected=Buffer.from(b);expected.writeBigUInt64LE(U(sum),end);const a=Buffer.from(b),r=Buffer.from(b),wm=Buffer.from(m.buffer);wm.fill(0xa5);b.copy(wm);assert.equal(arm(a,p,n),U(sum));assert.equal(rv(r,p,n),U(sum));assert.equal(U(f(p,n)),U(sum));assert.deepEqual(a,expected);assert.deepEqual(r,expected);assert.deepEqual(wm.subarray(0,b.length),expected);assert.ok(wm.subarray(b.length).every(x=>x===0xa5));cases++;}console.log({cases,architectureRuns:cases*3});
