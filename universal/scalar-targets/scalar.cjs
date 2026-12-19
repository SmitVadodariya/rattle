// Research translator for the pinned scalar expression only. Node handles IO.
'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
const hash = bytes => require('node:crypto').createHash('sha256').update(bytes).digest('hex');
const src = fs.readFileSync('universal/fixtures/scalar/src/main.rt','utf8');
const receipt = require('../evidence/043-reference-receipt.json').preparation;
assert.equal(hash(src),receipt.original_source_sha256);
const ops = {
  add: [0x6a,'add','addw'],
  mul: [0x6c,'mul','mulw']
};
function parse(s) {
  const m = /^fn scalar\(a: u32, b: u32\) -> u32 \{\s*a((?:\.wrapping_(?:add|mul)\([ab]\))+)\s*\}$/m.exec(s);
  if (!m) throw Error('unsupported scalar expression');
  const ir = [...m[1].matchAll(/\.wrapping_(add|mul)\(([ab])\)/g)].map(x=>[x[1],Number(x[2]==='b')]);
  assert(ir.length>0 && ir.length<=16);
  return ir;
}
const ir = parse(src);
assert.deepEqual(ir,[['add',1],['mul',1]]);
assert.throws(()=>parse(src.replace('wrapping_mul','checked_mul')),/unsupported/);
function wasm(ir) {
  const block = b=>[b.length,...b];
  const body = [0,0x20,0,...ir.flatMap(([op,i])=>[0x20,i,ops[op][0]]),0x0b];
  return Buffer.from([0,97,115,109,1,0,0,0,1,...block([1,96,2,127,127,1,127]),
    3,...block([1,0]),7,...block([1,1,102,0,0]),10,...block([1,...block(body)])]);
}
const inputs = [];
const edges=[0,1,2,2147483647,2147483648,4294967294,4294967295];
for(const a of edges)for(const b of edges)inputs.push([a,b]);
let seed=39n;
function next(){seed=(1664525n*seed+1013904223n)&4294967295n;return Number(seed);}
for(let i=0;i<65536;i++)inputs.push([next(),next()]);
const inbuf=Buffer.alloc(inputs.length*8);
const expected=Buffer.alloc(inputs.length*4);
inputs.forEach(([a,b],i)=>{
  inbuf.writeUInt32LE(a,8*i);inbuf.writeUInt32LE(b,8*i+4);
  expected.writeUInt32LE(Number((BigInt(a)*BigInt(b)+BigInt(b)**2n)&4294967295n),4*i);
});
function run(bytes) {
  const f=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.f;
  const out=Buffer.alloc(expected.length);
  inputs.forEach(([a,b],i)=>out.writeUInt32LE(f(a,b)>>>0,4*i));
  return out;
}
function check(bytes,name) {
  assert.equal(bytes.length,expected.length);
  const text=[];
  for(let i=0;i<inputs.length;i++){
    const n=bytes.readUInt32LE(i*4);
    assert.equal(n,expected.readUInt32LE(i*4),'row '+(i+1));
    text.push(n);
  }
  const lines=Buffer.from(text.join('\n')+'\n');
  assert.equal(hash(lines),receipt.expected_stdout_sha256);
  console.log(JSON.stringify({name,rows:text.length,binary:hash(bytes),decimal:hash(lines)}));
  return lines;
}
if(process.argv[2]){
  for(const path of process.argv.slice(2))check(fs.readFileSync(path),path);
  process.exit(0);
}
const moduleBytes=wasm(ir);
const out=run(moduleBytes);
const lines=check(out,'WebAssembly');
for(const expr of ['a.wrapping_mul(b)','a.wrapping_add(b).wrapping_mul(a)','a.wrapping_add(b).wrapping_add(b)']){
  const bad=parse(src.replace('a.wrapping_add(b).wrapping_mul(b)',expr));
  assert.throws(()=>check(run(wasm(bad)),expr),/row /);
}
console.log('Three wrong expressions and one unsupported operation rejected');
const dir='scalar-out/';
fs.mkdirSync(dir);
for(const [k,v] of Object.entries({'inputs.bin':inbuf,'expected.bin':expected,'scalar.wasm':moduleBytes,
  'wasm.bin':out,'wasm.stdout':lines,'expression.json':JSON.stringify(ir)+'\n'}))fs.writeFileSync(dir+k,v);
for(const arm of [true,false]){
  const opsText=ir.map(([op,i])=>arm?ops[op][1]+' w5,w5,w'+(3+i):ops[op][2]+' t5,t5,t'+(3+i));
  const code = arm ? [
    'adrp x0,inputs','add x0,x0,:lo12:inputs','adrp x1,outputs','add x1,x1,:lo12:outputs',
    'mov x6,x1','mov x2,#49','movk x2,#1,lsl #16','1:','ldp w3,w4,[x0],#8','mov w5,w3',
    ...opsText,'str w5,[x1],#4','subs x2,x2,#1','b.ne 1b','mov x0,#1','mov x1,x6',
    'mov x2,#196','movk x2,#4,lsl #16','mov x8,#64','svc #0','cmp x0,x2','cset w0,ne',
    'mov x8,#93','svc #0'
  ] : [
    '.option norelax','la t0,inputs','la t1,outputs','li t2,'+inputs.length,'1:',
    'lw t3,0(t0)','lw t4,4(t0)','mv t5,t3',...opsText,'sw t5,0(t1)','addi t0,t0,8',
    'addi t1,t1,4','addi t2,t2,-1','bnez t2,1b','li a0,1','la a1,outputs',
    'li a2,'+out.length,'li a7,64','ecall','sub a0,a0,a2','snez a0,a0','li a7,93','ecall'
  ];
  const assembly=['.text','.global _start','_start:',...code,'.section .rodata','.balign 16',
    'inputs:','.incbin "inputs.bin"','.bss','.balign 16','outputs:','.space '+out.length,''].join('\n');
  fs.writeFileSync(dir+(arm?'aarch64':'riscv64')+'.s',assembly);
}
