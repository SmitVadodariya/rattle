// Run beside reports 013 and 014 with Node 22+. Register bits are unsigned.
// A64 integer subset. Only unshifted register forms of ADD/SUB/AND/ORR/EOR.
// SDIV, UDIV and MSUB also support W registers. No memory, flags or SP.
'use strict';
const assert=require('node:assert/strict');
const U=BigInt.asUintN, S=BigInt.asIntN;
function step(w,r) {
  if(!Number.isInteger(w)||w<0||w>0xffffffff) throw Error('bad word');
  const n=w>>>31 ? 64 : 32;
  const read=i=>i===31 ? 0n : U(n,r[i]);
  const a=read(w>>>5&31), b=read(w>>>16&31), d=w&31;
  const key=(w&0x7fe0fc00)>>>0;
  let v;
  if((w&0x7fe08000)===0x1b008000) v=read(w>>>10&31)-a*b;
  else if(key===0x1ac00c00) v=b ? S(n,a)/S(n,b) : 0n;
  else if(key===0x1ac00800) v=b ? a/b : 0n;
  else {
    if(n!==64) throw Error('unsupported width');
    switch(key) {
      case 0x0b000000: v=a+b; break;
      case 0x4b000000: v=a-b; break;
      case 0x0a000000: v=a&b; break;
      case 0x2a000000: v=a|b; break;
      case 0x4a000000: v=a^b; break;
      case 0x1ac02000: v=a<<(b&63n); break;
      case 0x1ac02400: v=a>>(b&63n); break;
      case 0x1ac02800: v=S(64,a)>>(b&63n); break;
      default: throw Error('unsupported opcode');
    }
  }
  if(d!==31) r[d]=U(n,v);
}
module.exports={step};
if(require.main===module) {
  const rv=require('./014-rv64i.cjs'), m=require('./013-rv64m-wasm.cjs');
  const arm=Array(32).fill(0n), riscv=arm.slice();
  function wasm(n,code) {
    const t=n===64?126:127, body=[0,...code,11];
    assert.ok(body.length<125);
    return new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from([
      0,97,115,109,1,0,0,0,1,7,1,96,2,t,t,1,t,3,2,1,0,7,5,1,1,102,0,0,
      10,body.length+2,1,body.length,...body]))).exports.f;
  }
  // LLVM 19 checked the A64 fixture words. RV64I words from report 014.
  const alu=[
    [0x8b020020,0x00c58533,124],[0xcb020020,0x40c58533,125],
    [0x8a020020,0x00c5f533,131],[0xaa020020,0x00c5e533,132],
    [0xca020020,0x00c5c533,133],[0x9ac22020,0x00c59533,134],
    [0x9ac22420,0x00c5d533,136],[0x9ac22820,0x40c5d533,135]
  ];
  const edges=[0n,1n,-1n,2n,-2n,31n,32n,63n,64n,65n,0x7fffffffn,
    0x80000000n,0xffffffffn,0x100000000n,0x100000001n,1n<<63n,(1n<<63n)-1n];
  const pairs=edges.flatMap(a=>edges.map(b=>[a,b]));
  let seed=731n;
  function random(){
    seed=U(64,6364136223846793005n*seed+1n);
    return seed^(seed>>32n);
  }
  for(let i=0;i<512;i++) pairs.push([random(),random()]);
  const counts={alu:0,chains:0,ordinary:0,zero:0,overflow:0};
  function checkProgram(seq,inputs,label) {
    const f=wasm(64,[32,0,...seq.flatMap(([,,op])=>[32,1,op])]);
    for(const [a,b] of inputs) {
      arm[1]=riscv[11]=a; arm[2]=riscv[12]=b;
      for(const [aw,rw] of seq) {
        step(aw,arm); rv.step(rw,riscv);
        assert.equal(arm[0],riscv[10]);
        arm[1]=arm[0]; riscv[11]=riscv[10];
      }
      assert.equal(arm[0],U(64,f(a,b)));
      counts[label]++;
    }
  }
  for(const op of alu) checkProgram([op],pairs,'alu');
  // The harness feeds each result back as operand one. No branch or ABI claim.
  for(let i=0;i<64;i++) checkProgram(Array.from({length:12},
    ()=>alu[Number(random()%8n)]),pairs.slice(i,i+64),'chains');
  const rvWords=[0x02c5c533,0x02c5d533,0x02c5e533,0x02c5f533];
  for(const n of [32,64]) for(let k=0;k<4;k++) {
    const signed=k%2===0, rem=k>=2;
    const f=wasm(n,[32,0,32,1,(n===64?127:109)+k]);
    for(const [a,b] of pairs) {
      arm[1]=riscv[11]=a; arm[2]=riscv[12]=b;
      step((n===64?0x80000000:0)+(signed?0x1ac20c20:0x1ac20820),arm);
      if(rem) step(n===64?0x9b028403:0x1b028403,arm);
      m.step(rvWords[k]+(n===32?8:0),riscv);
      const got=arm[rem?3:0], rvBits=riscv[10];
      const args=n===64?[a,b]:[a,b].map(x=>Number(U(32,x)));
      const zero=U(n,b)===0n;
      const overflow=k===0 && S(n,a)===-(1n<<BigInt(n-1)) && S(n,b)===-1n;
      let expected;
      if(zero||overflow) {
        assert.throws(()=>f(...args),WebAssembly.RuntimeError);
        counts[zero?'zero':'overflow']++;
        expected=zero&&!rem ? 0n : U(n,a);
      } else {
        expected=U(n,BigInt(f(...args)));
        counts.ordinary++;
      }
      assert.equal(got,expected);
      // RV word operations sign-extend even unsigned results. A64 W writes clear high bits.
      assert.equal(rvBits,zero&&!rem ? U(64,-1n) : U(64,S(n,expected)));
    }
  }
  arm[31]=77n; step(0x8b0203ff,arm); assert.equal(arm[31],77n);
  arm[1]=5n; arm[2]=3n; step(0x8b020021,arm); assert.equal(arm[1],8n);
  assert.throws(()=>step(0x8b020420,arm),/unsupported/);
  assert.deepEqual(counts,{alu:6408,chains:4096,ordinary:6132,zero:272,overflow:4});
  console.log(counts);
}
