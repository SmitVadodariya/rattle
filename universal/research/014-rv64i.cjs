// RV64I v2.1 subset. Fixed 4-byte instructions, separate little-endian RAM,
// aligned data accesses only. PC is a byte offset into a bounded test program.
'use strict';
const assert = require('node:assert/strict');
const u = v => BigInt.asUintN(64,v), s = v => BigInt.asIntN(64,v);
const sx = (v,n) => (v << (32-n)) >> (32-n);
function step(word, r, ram, pc=0) {
  // JS bitwise operators silently coerce fractions and values outside u32.
  if (!Number.isInteger(word) || word < 0 || word > 0xffffffff) throw Error('bad word');
  if (!Number.isSafeInteger(pc) || pc < 0 || pc % 4) throw Error('invalid PC');
  const op=word&127, d=word>>>7&31, f=word>>>12&7, high=word>>>25;
  const read=i=>i ? u(r[i]) : 0n;
  const a=read(word>>>15&31), b=read(word>>>20&31);
  const imm=word>>20, low=high<<5|d;
  let result, next=pc+4;
  const reject=()=>{throw Error('unsupported instruction')};
  if(op===51) {
    const sh=b&63n;
    if(high===32 && f===0) result=a-b;
    else if(high===32 && f===5) result=s(a)>>sh;
    else if(high!==0) reject();
    else result=[a+b,a<<sh,BigInt(s(a)<s(b)),BigInt(a<b),a^b,a>>sh,a|b,a&b][f];
  } else if(op===19 && f===0) result=a+BigInt(imm);
  else if(op===99) {
    const offset=sx((high>>6)<<12|(d&1)<<11|(high&63)<<5|(d&30),13);
    const take=[a===b,a!==b,null,null,s(a)<s(b),s(a)>=s(b),a<b,a>=b][f];
    if(take===null) reject();
    if(take) {
      if(offset%4) throw Error('instruction alignment');
      next=pc+offset;
    }
  } else if(op===3 || op===35) {
    const store=op===35;
    if(f>(store?3:6)) reject();
    const n=1<<(f&3);
    const address=u(a+BigInt(store?sx(low,12):imm));
    if(address+BigInt(n)>BigInt(ram.length)) throw Error('outside RAM');
    const p=Number(address);
    if(p%n) throw Error('data alignment');
    if(store) {
      for(let i=0;i<n;i++) ram[p+i]=Number(b>>BigInt(i*8)&255n);
    } else {
      let x=0n;
      for(let i=n-1;i>=0;i--) x=x*256n+BigInt(ram[p+i]);
      result=f<4 ? BigInt.asIntN(n*8,x) : x;
    }
  } else reject();
  if(result!==undefined && d) r[d]=u(result);
  r[0]=0n;
  return next;
}
function run(code,r,ram,fuel) {
  if (!Number.isSafeInteger(fuel) || fuel < 0) throw Error('invalid step budget');
  let pc=0;
  while(pc!==code.length*4) {
    if(pc<0 || pc>code.length*4 || pc%4) throw Error('invalid PC');
    if(fuel--<=0) throw Error('step limit');
    pc=step(code[pc/4],r,ram,pc);
  }
  return r;
}
module.exports={step,run};
if(require.main===module) {
  const r=Array(32).fill(0n), mem=Buffer.alloc(128);
  // a0 = op(a1,a2). Compare with the corresponding executable WASM i64 op.
  const alu=[0x00c58533,0x40c58533,0x00c59533,0x00c5a533,0x00c5b533,
             0x00c5c533,0x00c5d533,0x40c5d533,0x00c5e533,0x00c5f533];
  const branches=[0x00c58463,0x00c59463,0x00c5c463,0x00c5d463,0x00c5e463,0x00c5f463];
  const wasm=[124,125,134,83,84,133,136,135,132,131,81,82,83,89,84,90];
  const vals=[0n,1n,2n,31n,32n,63n,64n,65n,-1n,-2n,1n<<63n,(1n<<63n)-1n];
  let checks=0;
  [...alu,...branches].forEach((word,i)=>{
    const op=wasm[i], type=op<100?127:126;
    const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,1,7,1,96,2,126,126,1,type,
         3,2,1,0,7,5,1,1,102,0,0,10,9,1,7,0,32,0,32,1,op,11]);
    const f=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.f;
    for(const a of vals) for(const b of vals) {
      r[11]=a; r[12]=b;
      const pc=step(word,r,mem,40), expected=f(a,b);
      if(i<10) assert.equal(r[10],u(BigInt(expected)));
      else assert.equal(pc,expected?48:44);
      checks++;
    }
  });
  const loads=[0x00058503,0x00059503,0x0005a503,0x0005b503,0x0005c503,0x0005d503,0x0005e503];
  const stores=[0x00c58023,0x00c59023,0x00c5a023,0x00c5b023];
  let accesses=0;
  for(const [i,word] of stores.entries()) for(const v of vals) {
    const size=1<<i, p=128-size;
    mem.fill(0xa5); r[11]=BigInt(p); r[12]=v;
    const ref=Buffer.from(mem), raw=Buffer.alloc(8);
    raw.writeBigUInt64LE(u(v)); raw.copy(ref,p,0,size);
    step(word,r,mem); assert.deepEqual(mem,ref); accesses++;
    step(loads[i],r,mem);
    assert.equal(r[10],u(size===8?ref.readBigInt64LE(p):BigInt(ref.readIntLE(p,size)))); accesses++;
    if(size<8) {
      step(loads[i+4],r,mem);
      assert.equal(r[10],BigInt(ref.readUIntLE(p,size))); accesses++;
    }
  }
  for(const word of [...loads,...stores]) {
    r[11]=128n;
    const before=Buffer.from(mem), state=r.slice();
    assert.throws(()=>step(word,r,mem),/outside RAM/);
    assert.deepEqual(mem,before); assert.deepEqual(r,state);
  }
  // Sum n signed words, store 64-bit total at the end of the array.
  const code=[0x00060c63,0x0005a683,0x00d50533,0x00458593,0xfff60613,0xfe0618e3,0x00a5b023];
  for(let n=0;n<=256;n++) {
    const pad=4*(n%2), end=pad+4*n;
    const data=Buffer.alloc(end+8);
    let sum=0n;
    for(let j=0;j<n;j++) {
      const x=Math.imul(j+1,0x9e3779b1);
      data.writeInt32LE(x,pad+j*4); sum+=BigInt(x);
    }
    const ref=Buffer.from(data); ref.writeBigInt64LE(sum,end);
    r.fill(0n); r[11]=BigInt(pad); r[12]=BigInt(n);
    run(code,r,data,5*n+2);
    assert.deepEqual(data,ref); assert.equal(r[10],u(sum));
  }
  r.fill(0n); r[12]=1n;
  assert.throws(()=>run(code,r,Buffer.alloc(12),7),/data alignment/);
  r[11]=1n;
  assert.throws(()=>step(loads[3],r,mem),/data alignment/);
  assert.throws(()=>step(0,r,mem),/unsupported/);
  assert.throws(()=>run([0x63],r,mem,3),/step limit/);
  // Each of the first three invalid encodings used to execute ADDI x1,x0,1.
  const addi = 0x100093, state = r.slice(), before = Buffer.from(mem);
  for (const word of [addi + 2**32, addi - 2**32, addi + 0.5, String(addi), NaN])
    assert.throws(() => step(word,r,mem), /bad word/);
  for (const pc of [2, -4, NaN])
    assert.throws(() => step(addi,r,mem,pc), /invalid PC/);
  for (const fuel of [undefined, NaN, Infinity, -1, 0.5])
    assert.throws(() => run([addi],r,mem,fuel), /invalid step budget/);
  assert.deepEqual(r,state);
  assert.deepEqual(mem,before);
  assert.equal(checks,2304); assert.equal(accesses,132);
  console.log({checks,accesses,bounds:11,programs:257,invalidInputs:13});
}
