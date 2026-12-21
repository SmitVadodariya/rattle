import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import {createHash} from 'node:crypto';
import {WASI} from 'node:wasi';
import {join} from 'node:path';
const [filename, receipt, dataPath] = process.argv.slice(2);
const bytes=fs.readFileSync(dataPath);
const hash=(b)=>createHash("sha256").update(b).digest('hex');
assert.equal(hash(bytes),'9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da');
assert.equal(bytes.lastIndexOf(10),bytes.length-1);
assert.equal(bytes.reduce((acc,b)=>acc+(b===10),0),65585);
const wasm=fs.readFileSync(filename), mod=new WebAssembly.Module(wasm);
assert.deepEqual(WebAssembly.Module.imports(mod), [{module:'wasi_snapshot_preview1',name:'fd_write',kind:'function'}]);
assert.deepEqual(WebAssembly.Module.exports(mod).sort((a,b)=>a.name.localeCompare(b.name)), [
  {name:'memory',kind:'memory'},{name:'write_linux_stdout_boundary',kind:'function'},
]);
const pos=131072;
const stream=join(receipt,'preview1-stdout.txt');
const stderr=join(receipt,'preview1-stderr.bin');
const fd1=fs.openSync(stream,'wx');
const fd2=fs.openSync(stderr,'wx');
function actual(stdout,stderr) {
 const wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},stdout,stderr,returnOnExit:true});
 const ex=new WebAssembly.Instance(mod,wasi.getImportObject());
 wasi.initialize(ex); return ex.exports;
}
let ticks=0;
try {
 const {memory,write_linux_stdout_boundary:write}=actual(fd1,fd2), ram=new Uint8Array(memory.buffer);
 for(let offset=0;offset<bytes.length;offset+=1024){
   const chunk=bytes.subarray(offset,offset+1024);ram.set(chunk,pos);
   assert.equal(write(1,pos,chunk.length),chunk.length);
   ticks++;
 }
 ram.set(bytes.subarray(0,12),pos);assert.equal(write(2,pos,12),12);
 assert.equal(write(1,0,0),0);
}finally {fs.closeSync(fd1);fs.closeSync(fd2);}
assert.deepEqual(fs.readFileSync(stream),bytes);
assert.deepEqual(fs.readFileSync(stderr),bytes.subarray(0,12));
const full=fs.openSync('/dev/full',fs.constants.O_WRONLY);
const bad=fs.openSync('/dev/null',fs.constants.O_RDONLY);
try {
 for(const [fd,errno] of [[full,-28],[bad,-9]]) {
   const {memory,write_linux_stdout_boundary:write}=actual(fd,fd);
   new Uint8Array(memory.buffer).set(bytes.subarray(0,8),pos);
   assert.equal(write(1,pos,8),errno);
 }
}finally{fs.closeSync(full);fs.closeSync(bad);}
let expected,rv,nwritten,seq=0;
const probe=new WebAssembly.Instance(mod,{wasi_snapshot_preview1:{fd_write(fd,vec,n,out){
 const mem=new DataView(probe.exports.memory.buffer);
 assert.equal(n,1);
 assert.equal(vec%4,0);assert.equal(out%4,0);assert.notEqual(vec,out);
 assert.deepEqual([fd,mem.getUint32(vec,true),mem.getUint32(vec+4,true)],expected);
 seq++;
 if(nwritten!==null) mem.setUint32(out,nwritten,true);
 return rv;
}}});
const w=probe.exports.write_linux_stdout_boundary;
const expectedStates=[];
for (const [nativeReturn,preview1Status,count,length] of [
 [7,0,7,7],[2,0,2,7],[0,0,0,7],[0,0,0,0],
 [-4,27,null,7],[-5,29,null,7],[-9,8,null,7],[-11,6,null,7],
 [-14,21,null,7],[-22,28,null,7],[-28,51,null,7],[-32,64,null,7],
]){
 rv=preview1Status; nwritten=count; expected=[1,length===0?1:pos,length];
 assert.equal(w(1,pos,length),nativeReturn);
 expectedStates.push({nativeReturn,preview1Status,count,length});
}
expected=[1,pos,7];rv=0;nwritten=8;assert.throws(()=>w(1,pos,7),WebAssembly.RuntimeError);
nwritten=null;assert.throws(()=>w(1,pos,7),WebAssembly.RuntimeError);
rv=65535;assert.throws(()=>w(1,pos,7),WebAssembly.RuntimeError);
const before=seq;
assert.equal(w(77,pos,7),-9);
assert.equal(w(1,0,7),-14);
assert.equal(w(1,0xffffffff,7),-14);
assert.equal(w(1,262144,1),-14);
assert.equal(w(1,pos,0x80000000),-22);
assert.equal(seq,before);
const m={mode:'WASI raw output adapter; data is genuine existing native 040 output, not Wasm-executed 040',
 original_lines:65585,original_bytes:bytes.length,original_sha256:hash(bytes),wasm_sha256:hash(wasm),
 real_wasi_calls_stdout_chunks:ticks,real_wasi_stderr_bytes:12,real_wasi_dev_full:-28,real_wasi_read_only_fd:-9,
 instrumentation:expectedStates,trap_controls:['invalid host count','unset host count','unknown host errno'],no_call_controls:5,
 running_host_arch:process.arch,v8:process.versions.v8,node:process.versions.node};
fs.writeFileSync(join(receipt,'wasi-report.json'),JSON.stringify(m,null,2)+'\n'); console.log(m);
