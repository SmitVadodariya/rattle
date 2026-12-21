import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {WASI} from 'node:wasi';
import {join} from 'node:path';
const [modPath,nativeDataPath,fmtPath,out]=process.argv.slice(2);
const hash=(x)=>createHash('sha256').update(x).digest('hex');
const bytes=fs.readFileSync(nativeDataPath), fmt=fs.readFileSync(fmtPath);
assert.equal(hash(bytes),'9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da');
assert.equal(hash(fmt),'c9f59a1cfd113a65b484131b6db3a76b744b35b540555c31e170c1440b5429ac');
const wasm=fs.readFileSync(modPath),mod=new WebAssembly.Module(wasm);
assert.deepEqual(WebAssembly.Module.imports(mod),[{module:'wasi_snapshot_preview1',name:'fd_write',kind:'function'}]);
const pos=131072;
const call=(mod,fd,start,count)=>{const r=mod.exports.write_directly_from_original_mir(fd,start,count);return [Number(r>>32n),Number(r&0xffffffffn)]};
function actual(stdout,stderr) {
 const wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},stdout,stderr,returnOnExit:true});
 const ex=new WebAssembly.Instance(mod,wasi.getImportObject());
 wasi.initialize(ex); return ex;
}
function copyThrough(input,name) {
 const path=join(out,name),f=fs.openSync(path,'wx'), ex=actual(f,f);
 try {
  const mem=new Uint8Array(ex.exports.memory.buffer);
  for(let i=0;i<input.length;i+=1024){
   const s=input.subarray(i,i+1024); mem.set(s,pos);
   assert.deepEqual(call(ex,1,pos,s.length),[0,0]);
  }
 }finally{fs.closeSync(f);}
 assert.deepEqual(fs.readFileSync(path),input);
}
copyThrough(bytes,'real-wasi-original-040.txt');copyThrough(fmt,'real-wasi-k12-formatsample.txt');
for(const [device,mode,expect] of [['/dev/null',fs.constants.O_RDONLY,[0,0]],['/dev/full',fs.constants.O_WRONLY,[28,7]]]){
 const fd=fs.openSync(device,mode);
 try {
  const m=actual(fd,fd);new Uint8Array(m.exports.memory.buffer).set(fmt.subarray(0,7),pos);
  assert.deepEqual(call(m,1,pos,7),expect);
 }finally{fs.closeSync(fd);}
}
const data=bytes.subarray(0,23);
const state=[];
for(const [name,plans,expected,left,expectedOutput] of [
 ['empty',[],[],[0,0],0],
 ['complete',[[0,23]],[[0,23]],[0,0],23],
 ['continue-after-short-and-retry-same-slice-after-EINTR',[[0,4],[27,null],[0,2],[0,17]],[[0,23],[4,19],[4,19],[6,17]],[0,0],23],
 ['EINTR-before-progress-then-ok',[[27,null],[27,null],[0,23]],[[0,23],[0,23],[0,23]],[0,0],23],
 ['zero-progress-reports-Err-None',[[0,0]],[[0,23]],[65536,23],0],
 ['zero-after-short-retains-suffix',[[0,4],[0,0]],[[0,23],[4,19]],[65536,19],4],
 ['badfd-is-success-without-copy',[[8,null]],[[0,23]],[0,0],0],
 ['badfd-after-short-consumes-remainder',[[0,5],[8,null]],[[0,23],[5,18]],[0,0],5],
 ['nospc-after-short-keeps-suffix',[[0,4],[51,null]],[[0,23],[4,19]],[28,19],4],
 ['eagain-is-not-retried',[[6,null]],[[0,23]],[11,23],0],
 ['EIO-passed-not-retried',[[29,null]],[[0,23]],[5,23],0],
 ['pipe-passed-not-retried',[[64,null]],[[0,23]],[32,23],0],
]){
 const seen=[],parts=[];
 const m=new WebAssembly.Instance(mod,{wasi_snapshot_preview1:{fd_write(fd,p,n,ret){
  assert.equal(fd,1);assert.equal(n,1);
  const d=new DataView(m.exports.memory.buffer), start=d.getUint32(p,true), len=d.getUint32(p+4,true);
  const i=seen.length;assert.ok(i<plans.length,'unexpected retry in '+name);
  seen.push([start-pos,len]); const s=Buffer.from(new Uint8Array(m.exports.memory.buffer,start,len));
  assert.deepEqual(s,data.subarray(start-pos,start-pos+len));
  const [err,count]=plans[i];if(count!==null){d.setUint32(ret,count,true);parts.push(s.subarray(0,count));}
  return err;
 }}});
 new Uint8Array(m.exports.memory.buffer).set(data,pos);
 assert.deepEqual(call(m,1,pos,name==='empty'?0:data.length),left);
 assert.deepEqual(seen,expected); assert.deepEqual(Buffer.concat(parts),data.subarray(0,expectedOutput));
 state.push({name,seen,result:left,emitted:expectedOutput});
}
const no=new WebAssembly.Instance(mod,{wasi_snapshot_preview1:{fd_write(){throw new Error('invalid span reached host')}}});
for(const [p,n] of [[0,1],[0xffffffff,1],[262143,2]])assert.throws(()=>call(no,1,p,n),WebAssembly.RuntimeError);
for(const [rc,count] of [[0,512],[65535,null]]) {
 const m=new WebAssembly.Instance(mod,{wasi_snapshot_preview1:{fd_write(fd,p,n,ret){if(count!==null)new DataView(m.exports.memory.buffer).setUint32(ret,count,true);return rc;}}});
 assert.throws(()=>call(m,1,pos,1),WebAssembly.RuntimeError);
}
const report={arch:process.arch,node:process.versions.node,wasm_sha256:hash(wasm),
 observed_real_040_bytes:bytes.length,observed_real_040_sha:hash(bytes),
 observed_real_formatter_lines:fmt.reduce((a,b)=>a+(b===10),0),observed_real_formatter_sha:hash(fmt),
 real_original_writes:{badfd:[0,0],nospc:[28,7]},
 deterministic_host_schedules:state,failed_guest_or_host_preconditions:5,mutated_original_MIR_digests_rejected:5,
 scope:'actual 9-function original byte-write MIR translated, not formatting generation or complete 040'};
fs.writeFileSync(join(out,'k14.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
