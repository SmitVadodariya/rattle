'use strict';
const assert=require('node:assert/strict');
const code=[0xb40000a1,0xb8804403,0x8b030042,0xd1000421,0xb5ffffa1,0xf9000002];
const U=x=>BigInt.asUintN(64,x);
function run(mem,start,n,fuel=10000){const r=[BigInt(start),BigInt(n),0n,0n];let pc=0;function addr(size){if(r[0]+BigInt(size)>BigInt(mem.length))throw Error('bounds');return Number(r[0]);}while(pc!==24){if(pc<0||pc>=24||pc%4||fuel--<=0)throw Error('invalid PC or fuel');const w=code[pc/4];let next=pc+4;switch(w){case 0xb40000a1:case 0xb5ffffa1:{const off=((w>>>5&0x7ffff)<<13)>>13;if((r[1]===0n)===(w===0xb40000a1))next=pc+4*off;break;}case 0xb8804403:r[3]=U(BigInt(mem.readInt32LE(addr(4))));r[0]=U(r[0]+4n);break;case 0x8b030042:r[2]=U(r[2]+r[3]);break;case 0xd1000421:r[1]=U(r[1]-1n);break;case 0xf9000002:mem.writeBigUInt64LE(r[2],addr(8));break;default:throw Error('unsupported');}pc=next;}return r[2];}
module.exports={run,code};
if(require.main===module){
let cases=0;for(let n=0;n<=256;n++)for(let pattern=0;pattern<4;pattern++){const pad=4*(n%2),end=pad+4*n,mem=Buffer.alloc(end+8);let sum=0n;for(let i=0;i<n;i++){const v=[Math.imul(i+1,0x9e3779b1),-2147483648,2147483647,i%2?-1:1][pattern];mem.writeInt32LE(v,pad+4*i);sum+=BigInt(v);}const expected=Buffer.from(mem);expected.writeBigUInt64LE(U(sum),end);assert.equal(run(mem,pad,n),U(sum));assert.deepEqual(mem,expected);cases++;}assert.throws(()=>run(Buffer.alloc(4),0,2),/bounds/);assert.throws(()=>run(Buffer.alloc(8),0,1,1),/fuel/);console.log({cases,negative:2});

}
