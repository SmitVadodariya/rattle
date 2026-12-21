import fs from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { WASI } from 'node:wasi';
import { join } from 'node:path';
const [wasmPath,originalPath,referenceName,dir]=process.argv.slice(2);
const hash=b=>createHash('sha256').update(b).digest('hex');
const original=fs.readFileSync(originalPath), reference=JSON.parse(fs.readFileSync(referenceName));
assert.equal(hash(original),'9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da');
assert.deepEqual(reference.native_stdout_bytes_per_barrier,[0,11,0,5,0,1000,0,33]);
const wasm=fs.readFileSync(wasmPath),module=new WebAssembly.Module(wasm);
assert.deepEqual(WebAssembly.Module.imports(module),[{module:'wasi_snapshot_preview1',name:'fd_write',kind:'function'}]);
const mainData=197120, suffix=199168, digitScratch=196864;
function bind(sink) {
 const wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},stdout:sink,stderr:sink,returnOnExit:true});
 const inst=new WebAssembly.Instance(module,wasi.getImportObject());wasi.initialize(inst);
 assert.equal(inst.exports.memory.buffer instanceof SharedArrayBuffer,false);
 return inst.exports;
}
const mem=m=>new Uint8Array(m.memory.buffer);
const write=(m,txt)=>{const b=Buffer.from(txt);mem(m).set(b,mainData);return m.write_real_stream(mainData,b.length)};
const print=(m,txt,tail='')=>{const b=Buffer.from(txt),c=Buffer.from(tail);mem(m).set(b,mainData);mem(m).set(c,suffix);return m.real_printer_hole(mainData,b.length,suffix,c.length);};
const state=m=>{const x=m.stream_state();return [Number(x&255n),Number((x>>8n)&65535n),Number((x>>24n)&65535n),Number(x>>48n)];};
const fixture=join(dir,'real-wasi-lifecycle.txt'),f=fs.openSync(fixture,'wx'),m=bind(f);
m.start_real_stdout();
const deltas=[],phases=[];
function snap(want) {
 const now=fs.fstatSync(f).size;
 deltas.push(now-(deltas.reduce((a,b)=>a+b,0))); assert.deepEqual(state(m),want);phases.push(want);
}
try {
 assert.equal(print(m,'alpha'),0);snap([1,0,5,1]);
 assert.equal(print(m,'+beta','\n'),0);snap([0,0,0,1]);
 assert.equal(print(m,'gamma'),0);snap([1,0,5,1]);
 assert.equal(m.flush_real_stream(),0);snap([0,0,0,1]);
 assert.equal(write(m,'P'.repeat(1000)),0);snap([1,0,1000,1]);
 assert.equal(write(m,'Q'.repeat(29)),0);snap([1,0,29,1]);
 assert.equal(print(m,'tail'),0);snap([1,0,33,1]);
 assert.equal(m.leave_real_stdout(7),7);snap([0,0,0,0]);
 assert.throws(()=>m.flush_real_stream(),WebAssembly.RuntimeError);
}finally{fs.closeSync(f);}
assert.deepEqual(deltas,reference.native_stdout_bytes_per_barrier);
assert.deepEqual(fs.readFileSync(fixture),Buffer.from('alpha+beta\ngamma'+'P'.repeat(1000)+'Q'.repeat(29)+'tail'));
const out=join(dir,'original-full-stream.txt'),dev=fs.openSync(out,'wx'),mm=bind(dev);
let outputCalls=0;
try {
 const ram=mem(mm),U=(v)=>BigInt.asUintN(32,v),scalar=(a,b)=>U(U(a+b)*b);
 const edge=[0n,1n,2n,2147483647n,2147483648n,4294967294n,4294967295n];
 mm.start_real_stdout();ram[suffix]=10;
 function value(n){
  const start=mm.original_decimal_spell(digitScratch,48,n);
  assert.equal(mm.real_printer_hole(digitScratch+start,48-start,suffix,1),0);
  outputCalls++;
 }
 for(const a of edge)for(const b of edge)value(scalar(a,b));
 let seed=39n;
 const step=()=>{seed=U(seed*1664525n+1013904223n);return seed;};
 for(let i=0;i<65536;i++){value(scalar(step(),step()));}
 assert.equal(mm.leave_real_stdout(0),0);
}finally{fs.closeSync(dev);}
const bytes=fs.readFileSync(out);assert.deepEqual(bytes,original);
const calls=[],emitted=[];
let plan=[];let checkReentry=false;
const fake=new WebAssembly.Instance(module,{wasi_snapshot_preview1:{fd_write(fd,p,n,res){
 assert.equal(fd,1);assert.equal(n,1);assert.ok(plan.length,'unexpected write during buffering');
 const d=new DataView(fake.exports.memory.buffer), start=d.getUint32(p,true),len=d.getUint32(p+4,true);
 const b=Buffer.from(new Uint8Array(fake.exports.memory.buffer,start,len));
 calls.push(b.toString());
 if(checkReentry){assert.throws(()=>fake.exports.flush_real_stream(),WebAssembly.RuntimeError);checkReentry=false;}
 const [status,count]=plan.shift();
 if(status===0){d.setUint32(res,count,true);emitted.push(b.subarray(0,count));}
 return status;
}}}).exports;
fake.start_real_stdout();
assert.equal(print(fake,'abc'),0);assert.deepEqual(state(fake),[1,0,3,1]);assert.equal(calls.length,0);
plan=[[0,1],[6,null]];checkReentry=true;
assert.equal(fake.flush_real_stream(),11);assert.deepEqual(state(fake),[1,1,3,1]);
assert.deepEqual(calls,['abc','bc']);assert.equal(plan.length,0);
plan=[[27,null],[0,2]];
assert.equal(fake.flush_real_stream(),0);assert.deepEqual(state(fake),[0,0,0,1]);
assert.deepEqual(calls,['abc','bc','bc','bc']);
assert.equal(Buffer.concat(emitted).toString(),'abc');
assert.equal(print(fake,'pending'),0);
plan=[[0,0]];assert.equal(fake.flush_real_stream(),65536);assert.deepEqual(state(fake),[1,0,7,1]);
plan=[[51,null]];assert.equal(fake.leave_real_stdout(9),9);assert.deepEqual(state(fake),[1,0,7,0]);
assert.equal(plan.length,0);
assert.throws(()=>print(fake,'no writes after exit'),WebAssembly.RuntimeError);
const full=fs.openSync('/dev/full',fs.constants.O_WRONLY),hard=bind(full);
try {hard.start_real_stdout();assert.equal(print(hard,'full'),0);assert.equal(hard.flush_real_stream(),28);
 assert.deepEqual(state(hard),[1,0,4,1]);assert.equal(hard.leave_real_stdout(0),0);assert.deepEqual(state(hard),[1,0,4,0]);}
finally {fs.closeSync(full);}
const report={arch:process.arch,wasm_sha256:hash(wasm),captured_native_deltas:deltas,observed_state_phases:phases,
  calls_under_fault_injection:calls,bytes_written_under_fault_injection:Buffer.concat(emitted).toString(),
  original_040_lines:outputCalls,original_040_bytes:bytes.length,stdout_sha256:hash(bytes),
  meaningful_controls:['short+EAGAIN retains suffix','retry EINTR and continue','zero pending retained',
  'ENOSPC during real WASI flush retains pending','final flush preserves the actual original status even on ENOSPC',
  'reject reentrant WASI callback and calls after exit','5 dirty original bodies refused'],
  scope:'actual original buffered Stream and Printer finish through WASI, unshared exclusive-instance guard; source numeric entry still external'};
fs.writeFileSync(join(dir,'k17.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
