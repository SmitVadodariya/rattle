'use strict';
const assert=require('node:assert/strict');
// Shared memory, i32.atomic.rmw.cmpxchg and i32.atomic.rmw.add.
const u=n=>{const a=[];do{a.push((n&127)|(n>127?128:0));n>>>=7;}while(n);return a;};
const sec=(id,a)=>[id,...u(a.length),...a];
const body=a=>[...u(a.length+2),0,...a,11];
const bytes=[0,97,115,109,1,0,0,0,...sec(1,[2,96,3,127,127,127,1,127,96,2,127,127,1,127]),...sec(3,[2,0,1]),...sec(5,[1,3,1,1]),...sec(7,[3,3,99,97,115,0,0,3,97,100,100,0,1,3,109,101,109,2,0]),...sec(10,[2,...body([32,0,32,1,32,2,254,72,2,0]),...body([32,0,32,1,254,30,2,0])])];
const {cas,add,mem}=new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from(bytes))).exports;

const fs = require('node:fs'), path = require('node:path');
const run = require('node:child_process').execFileSync;
const tmp = fs.mkdtempSync(path.join(require('node:os').tmpdir(),'atomic-'));
const save = (name,data) => {
  if (process.env.GITHUB_ACTIONS === 'true') {
    fs.mkdirSync('evidence/033',{recursive:true});
    fs.writeFileSync('evidence/033/'+name,data);
  }
};
// Eight words: memory, expected, desired, delta, CAS return, add return,
// post-CAS memory, guard. Compare every byte with a BigInt oracle.
const input = Buffer.alloc(8192,0xa5);
const edge = [0,1,0xffffffff,0x80000000,0x7fffffff,2,0xfffffffe,0x55555555];
let seed = 33;
function next(){ seed = (Math.imul(seed,1664525)+1013904223)>>>0; return seed; }
for(let i=0;i<256;i++){
  const old = i<64 ? edge[i>>3] : next();
  const desired = i<64 ? edge[i%8] : next();
  const delta = i<64 ? edge[(i+(i>>3))%8] : next();
  [old,i%2 ? old : (old^1)>>>0,desired,delta].forEach((x,j)=>input.writeUInt32LE(x,i*32+j*4));
}
const expected = Buffer.from(input), wasm = Buffer.from(input);
const memory = Buffer.from(mem.buffer);
for(let p=0;p<input.length;p+=32){
  const [old,match,value,delta] = [0,4,8,12].map(j=>input.readUInt32LE(p+j));
  const after = old===match ? value : old;
  expected.writeUInt32LE(Number(BigInt.asUintN(32,BigInt(after)+BigInt(delta))),p);
  [old,after,after].forEach((x,i)=>expected.writeUInt32LE(x,p+16+i*4));
  input.copy(memory,p,p,p+32);
  memory.writeInt32LE(cas(p,match,value),p+16);
  memory.writeUInt32LE(memory.readUInt32LE(p),p+24);
  memory.writeInt32LE(add(p,delta),p+20);
  memory.copy(wasm,p,p,p+32);
}
save('input.bin',input); save('expected.bin',expected); save('module.wasm',Uint8Array.from(bytes));
function verify(name,out){
  save(name+'.bin',out);
  assert.equal(out.length,expected.length);
  const pos=expected.findIndex((x,i)=>x!==out[i]);
  assert.equal(pos,-1,name+' first differing byte '+pos);
  console.log(name,'256 atomic pairs passed');
}
verify('wasm',wasm);
const targets = [
 ['x86_64','',[],`
 lea data(%rip),%rsi
 mov $256,%ecx
1:
 mov 4(%rsi),%eax
 mov 8(%rsi),%edx
 lock cmpxchgl %edx,(%rsi)
 mov %eax,16(%rsi)
 mov (%rsi),%eax
 mov %eax,24(%rsi)
 mov 12(%rsi),%eax
 lock xaddl %eax,(%rsi)
 mov %eax,20(%rsi)
 add $32,%rsi
 loop 1b
 mov $1,%eax
 mov $1,%edi
 lea data(%rip),%rsi
 mov $8192,%edx
 syscall
 mov $60,%eax
 xor %edi,%edi
 syscall`],
 ['aarch64','aarch64-linux-gnu-', ['qemu-aarch64','-cpu','max'],`
 .arch armv8.1-a+lse
 ldr x9,=data
 mov x10,#256
1:
 ldr w1,[x9,#4]
 ldr w2,[x9,#8]
 casal w1,w2,[x9]
 str w1,[x9,#16]
 ldr w3,[x9]
 str w3,[x9,#24]
 ldr w4,[x9,#12]
 ldaddal w4,w5,[x9]
 str w5,[x9,#20]
 add x9,x9,#32
 subs x10,x10,#1
 b.ne 1b
 mov x0,#1
 ldr x1,=data
 mov x2,#8192
 mov x8,#64
 svc #0
 mov x0,#0
 mov x8,#93
 svc #0
 .ltorg`],
 ['riscv64','riscv64-linux-gnu-', ['qemu-riscv64'],`
 .option norelax
 la t0,data
 li t1,256
1:
 lw t2,4(t0)
 lw t3,8(t0)
2:
 lr.w.aq t4,(t0)
 bne t4,t2,3f
 sc.w.rl t5,t3,(t0)
 bnez t5,2b
3:
 sw t4,16(t0)
 lw t5,0(t0)
 sw t5,24(t0)
 lw t6,12(t0)
 amoadd.w.aqrl t4,t6,(t0)
 sw t4,20(t0)
 addi t0,t0,32
 addi t1,t1,-1
 bnez t1,1b
 li a0,1
 la a1,data
 li a2,8192
 li a7,64
 ecall
 li a0,0
 li a7,93
 ecall`]
];
try {
  fs.writeFileSync(path.join(tmp,'input.bin'),input);
  for(const [arch,prefix,emu,body] of targets){
    if (!prefix && (process.arch!=='x64'||process.platform!=='linux')) {
      if(process.env.GITHUB_ACTIONS) throw Error('Linux x64 runner required');
      console.log('SKIP',arch); continue;
    }
    const asm='.text\n.global _start\n_start:\n'+body+'\n.data\n.balign 32\ndata:\n.incbin "input.bin"\n';
    save(arch+'.s',asm);
    const opts={cwd:tmp,timeout:5000};
    try {run(prefix+'as',['-o','obj','-'],{...opts,input:asm});}
    catch(e){if(e.code!=='ENOENT'||process.env.GITHUB_ACTIONS)throw e;console.log('SKIP',arch);continue;}
    run(prefix+'ld',['-static','-o','program','obj'],opts);
    save(arch+'.elf',fs.readFileSync(path.join(tmp,'program')));
    const [cmd,...args]=[...emu,'./program'];
    verify(arch,run(cmd,args,opts));
  }
} finally {fs.rmSync(tmp,{recursive:true,force:true});}
