'use strict';
// (A + B) * B modulo 2^32, with n = row number.
const fs=require('node:fs'), path=require('node:path');
const run=require('node:child_process').execFileSync;
const assert=require('node:assert/strict');
const ci=process.env.GITHUB_ACTIONS==='true';
const dir=ci?'evidence/036':fs.mkdtempSync(path.join(require('node:os').tmpdir(),'vec-'));
fs.mkdirSync(dir,{recursive:true});
const save=(name,data)=>fs.writeFileSync(path.join(dir,name),data);
const input=Buffer.alloc(66*864,0xa5);
let seed=36;
function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed;}
const edges=[0xffffffff,0x80000000,0x7fffffff,1,0,2,0xfffffffe];
for(let n=0;n<66;n++)for(let i=0;i<n;i++){
  const p=n*864+4*i;
  input.writeUInt32LE(i<7?edges[i]:rand(),p);
  input.writeUInt32LE(i<7?edges[(n+i)%7]:rand(),p+288);
}
const ref=Buffer.from(input);
for(let n=0;n<66;n++)for(let i=0;i<n;i++){
  const p=n*864+4*i, a=BigInt(input.readUInt32LE(p)), b=BigInt(input.readUInt32LE(p+288));
  ref.writeUInt32LE(Number(BigInt.asUintN(32,(a+b)*b)),p+576);
}
save('input.bin',input);save('expected.bin',ref);
function check(name,out){
  save(name+'.bin',out);
  assert.equal(out.length,ref.length);
  const pos=ref.findIndex((v,i)=>v!==out[i]);
  assert.equal(pos,-1,name+' mismatch at byte '+pos);
  console.log(name,'66 lengths, 2145 lanes, all guards matched');
}
// Copy the final partial group through padded scratch and commit only active lanes.
const load=p=>[65,p,253,0,0,0];
const body=[0,65,32,...load(0),...load(16),253,174,1,...load(16),253,181,1,253,11,0,0,11];
const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,1,4,1,96,0,0,3,2,1,0,5,3,1,0,1,
  7,9,2,1,102,0,0,1,109,2,0,10,body.length+2,1,body.length,...body]);
save('simd.wasm',bytes);
const {m,f}=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
const scratch=Buffer.from(m.buffer),out=Buffer.from(input);
for(let n=0;n<66;n++)for(let i=0;i<n;i+=4){
  const p=n*864+4*i;
  input.copy(scratch,0,p,p+16);input.copy(scratch,16,p+288,p+304);
  f();scratch.copy(out,p+576,32,32+4*Math.min(4,n-i));
}
check('wasm',out);
const arm=`
 ldr x9,=data
 mov x10,#0
1:
 mov x0,x9
 add x1,x9,#288
 add x2,x9,#576
 mov x3,x10
2:
 cmp x3,#4
 b.lo 3f
 ldr q0,[x0],#16
 ldr q1,[x1],#16
 add v0.4s,v0.4s,v1.4s
 mul v0.4s,v0.4s,v1.4s
 str q0,[x2],#16
 sub x3,x3,#4
 b 2b
3:
 cbz x3,4f
 ldr w4,[x0],#4
 ldr w5,[x1],#4
 add w4,w4,w5
 mul w4,w4,w5
 str w4,[x2],#4
 sub x3,x3,#1
 b 3b
4:
 add x9,x9,#864
 add x10,x10,#1
 cmp x10,#66
 b.lo 1b
 mov x0,#1
 ldr x1,=data
 mov x2,#57024
 mov x8,#64
 svc #0
 mov x0,#0
 mov x8,#93
 svc #0
 .ltorg`;
const rv=`
 .option norelax
 la s0,data
 li s1,0
 li s2,66
1:
 mv a0,s0
 addi a1,s0,288
 addi a2,s0,576
 mv a3,s1
2:
 beqz a3,3f
 vsetvli t0,a3,e32,m1,ta,ma
 vle32.v v1,(a0)
 vle32.v v2,(a1)
 vadd.vv v3,v1,v2
 vmul.vv v3,v3,v2
 vse32.v v3,(a2)
 sub a3,a3,t0
 slli t1,t0,2
 add a0,a0,t1
 add a1,a1,t1
 add a2,a2,t1
 j 2b
3:
 addi s0,s0,864
 addi s1,s1,1
 blt s1,s2,1b
 li a0,1
 la a1,data
 li a2,57024
 li a7,64
 ecall
 li a0,0
 li a7,93
 ecall`;
for(const [arch,asm] of [['aarch64',arm],['riscv64',rv]]){
  const prefix=arch+'-linux-gnu-', opts={cwd:dir,timeout:10000};
  const isRV=arch==='riscv64';
  save(arch+'.s','.text\n.global _start\n_start:\n'+asm+'\n.data\n.balign 32\ndata:\n.incbin "input.bin"\n');
  try {run(prefix+'as',[...(isRV?['-march=rv64gcv']:[]),'-o',arch+'.o',arch+'.s'],opts);}
  catch(e){if(ci||e.code!=='ENOENT')throw e; console.log('SKIP',arch);continue;}
  run(prefix+'ld',['-static','-o',arch+'.elf',arch+'.o'],opts);
  for(const bits of isRV?[128,256,512]:[128]){
    const args=isRV?['-cpu','rv64,v=true,vlen='+bits+',elen=64,vext_spec=v1.0']:[];
    check(arch+'-'+bits,run('qemu-'+arch,[...args,'./'+arch+'.elf'],opts));
  }
}
if(!ci)fs.rmSync(dir,{recursive:true,force:true});
