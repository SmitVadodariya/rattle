// node 018-abi.cjs. Fixed AAPCS64 and RV64 LP64 integer fixtures.
// f(n,b..h,z) = n ? n + f(n-1,b..h,z) : z+b+...+h (mod 2^64).
// Ninth argument occupies [entry SP]. Nonleaf frames reserve 32 bytes:
// outgoing z at 0, untouched padding at 8, saved x19/s0 at 16, LR/ra at 24.
// No platform frame-chain requirement assumed. Only the listed encodings run.
'use strict';
const assert=require('node:assert/strict');
const U=x=>BigInt.asUintN(64,x);
const arm=[
  0xb40001c0,0xd10083ff,0xf9000ffe,0xf9000bf3,0xaa0003f3,
  0xf94013e9,0xf90003e9,0xd1000400,0x97fffff8,0x8b130000,
  0xf9400bf3,0xf9400ffe,0x910083ff,0xd65f03c0,0xf94003e0,
  ...Array.from({length:7},(_,i)=>0x8b000000+((i+1)<<16)),0xd65f03c0
];
const rv=[
  0x02050c63,0xfe010113,0x00113c23,0x00813823,0x00050413,
  0x02013283,0x00513023,0xfff50513,0xfe1ff0ef,0x00850533,
  0x01013403,0x01813083,0x02010113,0x00008067,0x00013503,
  ...Array.from({length:7},(_,i)=>0x00050533+((i+11)<<20)),0x00008067
];
module.exports={arm,rv};
function run(isArm,args,fault='') {
  const words=isArm?arm:rv, a=isArm?0:10, saved=isArm?19:8, lr=isArm?30:1;
  const preserved=isArm?[19,20,21,22,23,24,25,26,27,28,29]:[8,9,18,19,20,21,22,23,24,25,26,27];
  const r=Array.from({length:32},(_,i)=>0x1234567800000000n+BigInt(i));
  const top=32*Number(args[0])+32, mem=Buffer.alloc(top+32,0xa5);
  let sp=top, pc=0, fuel=32*(Number(args[0])+1), calls=0;
  const stop=0x4000;
  r[lr]=BigInt(stop);
  args.slice(0,8).forEach((v,i)=>r[a+i]=U(v));
  mem.writeBigUInt64LE(U(args[8]),top);
  const initial=Buffer.from(mem), frames=[];
  const checkSP=()=>{
    assert.equal(sp%16,0,'alignment');
    assert.ok(sp>=32 && sp<=top,'stack bounds');
  };
  const load=off=>mem.readBigUInt64LE(sp+off);
  const store=(off,x)=>mem.writeBigUInt64LE(x,sp+off);
  while(pc!==stop) {
    assert.ok(fuel-- > 0 && pc%4===0 && pc>=0 && pc<words.length*4,'control');
    checkSP();
    if(pc===0) {
      assert.equal(r[a],args[0]-BigInt(calls++));
      for(let j=1;j<8;j++) assert.equal(r[a+j],U(args[j]));
      assert.equal(load(0),U(args[8]),'argument nine');
      frames.push({sp,ret:r[lr],saved:preserved.map(i=>r[i])});
    }
    const w=words[pc/4];
    let next=pc+4;
    switch(w) {
      case 0xb40001c0: case 0x02050c63: if(!r[a]) next=pc+56; break;
      case 0xd10083ff: case 0xfe010113: sp-=fault==='align'?24:32; break;
      case 0xf9000ffe: case 0x00113c23: store(24,r[lr]); if(fault==='guard') store(-8,0n); break;
      case 0xf9000bf3: case 0x00813823: store(16,r[saved]); break;
      case 0xaa0003f3: case 0x00050413: r[saved]=r[a]; break;
      case 0xf94013e9: case 0x02013283: r[isArm?9:5]=load(32); break;
      case 0xf90003e9: case 0x00513023: store(0,r[isArm?9:5]^(fault==='arg'?1n:0n)); break;
      case 0xd1000400: case 0xfff50513: r[a]=U(r[a]-1n); break;
      case 0x97fffff8: case 0xfe1ff0ef: r[lr]=BigInt(next); next=pc-32; break;
      case 0x8b130000: case 0x00850533: r[a]=U(r[a]+r[saved]); break;
      case 0xf9400bf3: case 0x01013403: r[saved]=load(16)^(fault==='saved'?1n:0n); break;
      case 0xf9400ffe: case 0x01813083: r[lr]=load(24)^(fault==='link'?4n:0n); break;
      case 0x910083ff: case 0x02010113: sp+=fault==='sp'?16:32; break;
      case 0xf94003e0: case 0x00013503: r[a]=load(0); break;
      case 0xd65f03c0: case 0x00008067: {
        const entry=frames.pop();
        assert.equal(sp,entry.sp,'restoration');
        assert.equal(r[lr],entry.ret,'return address');
        assert.deepEqual(preserved.map(i=>r[i]),entry.saved,'callee saved');
        next=Number(r[lr]); break;
      }
      default:
        assert.ok(pc>=60 && pc<=84,'unknown instruction');
        r[a]=U(r[a]+r[isArm?w>>>16&31:w>>>20&31]);
    }
    pc=next;
  }
  assert.equal(frames.length,0);
  assert.equal(calls,Number(args[0])+1);
  assert.deepEqual(mem.subarray(0,32),initial.subarray(0,32),'guard');
  assert.deepEqual(mem.subarray(top),initial.subarray(top),'caller memory');
  for(let p=32;p<top;p+=32) assert.deepEqual(mem.subarray(p+8,p+16),initial.subarray(p+8,p+16));
  return r[a];
}
// WASM passes all nine arguments as typed i64 parameters.
const get=i=>[32,i];
const rest=Array.from({length:8},(_,i)=>get(i+1)).flat();
const body=[0,...get(0),80,4,126,...get(8),
  ...Array.from({length:7},(_,i)=>[...get(i+1),124]).flat(),
  5,...get(0),...get(0),66,1,125,...rest,16,0,124,11,11];
const sec=(id,b)=>[id,b.length,...b];
function test(){
  const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,
    ...sec(1,[1,96,9,...Array(9).fill(126),1,126]),...sec(3,[1,0]),
    ...sec(7,[1,1,102,0,0]),...sec(10,[1,body.length,...body])]);
  const f=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.f;
  let cases=0,negative=0;
  for(let n=0n;n<=64n;n++) for(const base of [0n,-1n,1n<<63n,(1n<<64n)-3n]) {
    const args=[n,...Array.from({length:8},(_,j)=>base+BigInt((j+1)*137))];
    const expected=U(n*(n+1n)/2n+args.slice(1).reduce((x,y)=>x+y));
    assert.equal(U(f(...args)),expected);
    for(const isArm of [true,false]) assert.equal(run(isArm,args),expected);
    cases++;
  }
  for(const isArm of [true,false]) for(const [fault,msg] of Object.entries({
    align:'alignment',saved:'callee saved',link:'return address',arg:'argument nine',
    sp:'restoration',guard:'guard'
  })) {
    assert.throws(()=>run(isArm,[3n,1n,2n,3n,4n,5n,6n,7n,8n],fault),new RegExp(msg));
    negative++;
  }
  console.log({cases,runs:cases*3,negative});
}
if(require.main===module) test();
