// Run with Node 22+. RV64M division subset, register bits represented as unsigned BigInts.
// https://docs.riscv.org/reference/isa/unpriv/m-st-ext.html
// https://www.w3.org/TR/wasm-core/
'use strict';
const assert = require('node:assert/strict');
const U = BigInt.asUintN, S = BigInt.asIntN;
function step(word, regs) {
  const opcode = word & 127, fn = (word >>> 12) & 7;
  if (!Number.isInteger(word) || word < 0 || word > 0xffffffff ||
      (word >>> 25) !== 1 || ![51,59].includes(opcode) || fn < 4)
    throw Error('unsupported RV64M instruction');
  const width = opcode === 59 ? 32 : 64;
  const read = i => (fn & 1 ? U : S)(width, i ? regs[i] : 0n);
  const a = read((word >>> 15) & 31), b = read((word >>> 20) & 31);
  const abs = x => x < 0n ? -x : x;
  const x = abs(a), y = abs(b);
  let q = 0n, r = 0n;
  // Unsigned long division. With y=0 every quotient bit is set and r=x.
  for (let bit = BigInt(width-1); bit >= 0n; bit--) {
    r = (r << 1n) | ((x >> bit) & 1n);
    if (r >= y) { r -= y; q |= 1n << bit; }
  }
  if (b && (a < 0n) !== (b < 0n)) q = -q;
  if (a < 0n) r = -r;
  const rd = (word >>> 7) & 31;
  if (rd) regs[rd] = U(64, S(width, fn & 2 ? r : q));
  regs[0] = 0n;
}

// Restricted WASM expression interpreter for local.get 0/1 and eight div/rem ops.
// Input is an instruction body without the terminal end. Reject mixed widths.
function interpret(code, width, args) {
  const stack = [];
  let trap;
  const base = width === 32 ? 109 : 127;
  assert.ok([32,64].includes(width));
  for (let i=0; i<code.length; i++) {
    if (code[i] === 32) {
      const id = code[++i];
      if (![0,1].includes(id)) throw Error('bad local');
      stack.push(U(width,args[id]));
      continue;
    }
    const k = code[i]-base;
    if (![0,1,2,3].includes(k) || stack.length<2) throw Error('bad expression');
    const pop = () => (k%2 ? U : S)(width,stack.pop());
    const b=pop(), a=pop();
    if (!b) { stack.push(0n); trap ??= 'zero'; continue; }
    if (k===0 && a===-(1n<<BigInt(width-1)) && b===-1n) { stack.push(0n); trap ??= 'overflow'; continue; }
    stack.push(U(width,k<2 ? a/b : a%b));
  }
  if (stack.length!==1) throw Error('bad stack');
  return trap ?? stack[0];
}

function wasm(width,code) {
  const t=width===32 ? 127 : 126;
  const body=[0,...code,11];
  assert.ok(body.length<125);
  const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,
    1,7,1,96,2,t,t,1,t,3,2,1,0,7,5,1,1,102,0,0,
    10,body.length+2,1,body.length,...body]);
  return new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.f;
}
module.exports={step,interpret};
if (require.main===module) {
  // LLVM 19 disassembly checked a0,a1,a2 for each of these eight encodings.
  const words=[0x02c5c533,0x02c5d533,0x02c5e533,0x02c5f533,
               0x02c5c53b,0x02c5d53b,0x02c5e53b,0x02c5f53b];
  let seed=137n;
  const random=()=>{
    seed=U(64,seed*6364136223846793005n+1442695040888963407n);
    return seed ^ (seed >> 32n);
  };
  const edges=[0n,1n,-1n,2n,-2n,3n,-3n,0x7fffffffn,0x80000000n,
    0xffffffffn,0x100000000n,0x100000001n,0x7fffffffffffffffn,1n<<63n];
  const pairs=edges.flatMap(a=>edges.map(b=>[a,b]));
  for(let i=0;i<2048;i++) pairs.push([random(),random()]);
  const stats={ordinary:0,zero:0,overflow:0};
  const regs=Array(32).fill(0n);
  for (const [i,word] of words.entries()) {
    const w=i<4?64:32, k=i%4;
    const code=[32,0,32,1,(w===32?109:127)+k];
    const f=wasm(w,code);
    for (const args of pairs) {
      const expected=interpret(code,w,args);
      const inputs=w===32 ? args.map(v=>Number(U(32,v))) : args;
      [regs[11],regs[12]]=args;
      step(word,regs);
      let result=expected;
      if (typeof expected==='string') {
        assert.throws(()=>f(...inputs),WebAssembly.RuntimeError);
        stats[expected]++;
        result=expected==='zero' && k<2 ? -1n : args[0];
      } else {
        assert.equal(U(w,BigInt(f(...inputs))),expected);
        stats.ordinary++;
      }
      const bits=U(w,result);
      const extended=w===32 && bits>=0x80000000n ? bits|0xffffffff00000000n : bits;
      assert.equal(regs[10],extended);
    }
  }
  regs[11]=21n; regs[12]=3n;
  step(words[0]+128,regs); // rd aliases rs1
  assert.equal(regs[11],7n);
  step(words[0] & ~(31<<7),regs);
  assert.equal(regs[0],0n);
  assert.throws(()=>step(0x02c58533,regs),/unsupported/);
  assert.throws(()=>interpret([32,0,32,1,127],32,[1n,1n]),/bad expression/);
  assert.throws(()=>interpret([32,0,32,1,109,255],32,[1n,0n]),/bad expression/);
  assert.deepEqual(stats,{ordinary:17724,zero:224,overflow:4});
  console.log(stats);
}
