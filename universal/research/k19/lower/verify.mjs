import fs from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { WASI } from 'node:wasi';
import { join } from 'node:path';
const [mainWasm,k10Wasm,scalarWasm,originalPath,mutantPath,mutationJson,dir]=process.argv.slice(2);
const sha=b=>createHash('sha256').update(b).digest('hex');
const read=p=>fs.readFileSync(p);
const original=read(originalPath),mutant=read(mutantPath),change=JSON.parse(read(mutationJson));
assert.equal(sha(original),'9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da');
assert.equal(sha(mutant),change.mutated_stdout_sha);
assert.equal(change.first_changed_line,50);
const prog=read(mainWasm),ki=read(k10Wasm),ks=read(scalarWasm);
assert.equal(sha(ki),'80d915928ff5053d7df7d79896ffad4a0228aa3b04cef92e35c4ce1e42b62f23');
assert.equal(sha(ks),'43da0eaa0578aba2e361b23f2c15af719b4ecca16f7b722394152fedd8bdd7c7');
const mod=new WebAssembly.Module(prog),itMod=new WebAssembly.Module(ki),scalarMod=new WebAssembly.Module(ks);
assert.deepEqual(WebAssembly.Module.imports(itMod),[]);
assert.deepEqual(WebAssembly.Module.imports(scalarMod),[]);
assert.deepEqual(WebAssembly.Module.imports(mod).map(i=>i.module+'.'+i.name).sort(),[
 'rattle_verified_core.drop','rattle_verified_core.into_iter','rattle_verified_core.next','rattle_verified_core.scalar','wasi_snapshot_preview1.fd_write']);
function execute(name,path,fixture){
 const fd=fs.openSync(path,'wx'),wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},stdout:fd,stderr:fd,returnOnExit:true});
 const it=new WebAssembly.Instance(itMod).exports, arithmetic=new WebAssembly.Instance(scalarMod).exports;
 const K=new Uint8Array(it.memory.buffer), AK=256, IK=64, OK=128;
 const counts={into_iter:0,next:0,drop:0};
 function take(P,p,bytes){
   p = p>>>0;assert.ok(p>=1024&&p+bytes<=P.length);
   return P.subarray(p,p+bytes);
 }
 let instance;
 const arch=wasi.getImportObject();
 arch.rattle_verified_core={
   into_iter(a,x){
    const P=new Uint8Array(instance.exports.memory.buffer);
    K.set(take(P,a,28),AK);
    const ptr=it.init(AK);assert.equal(ptr,IK);
    take(P,x,36).set(K.subarray(IK,IK+36));counts.into_iter++;
   },
   next(x,v){
    const P=new Uint8Array(instance.exports.memory.buffer);
    K.set(take(P,x,36),IK);
    const ptr=it.next(IK);assert.equal(ptr,OK);
    take(P,x,36).set(K.subarray(IK,IK+36));
    take(P,v,8).set(K.subarray(OK,OK+8));counts.next++;
   },
   drop(x){
    const P=new Uint8Array(instance.exports.memory.buffer);
    K.set(take(P,x,36),IK);
    const status=it.drop(IK);assert.equal(status,0);
    take(P,x,36).set(K.subarray(IK,IK+36));counts.drop++;
   },
   scalar:arithmetic.scalar
 };
 try{
  instance=new WebAssembly.Instance(mod,arch);wasi.initialize(instance);
  assert.equal(instance.exports.memory.buffer instanceof SharedArrayBuffer,false);
  assert.equal(instance.exports[name](),0);
  assert.deepEqual(counts,{into_iter:8,next:64,drop:8});
  assert.throws(()=>instance.exports[name](),WebAssembly.RuntimeError);
 }finally{fs.closeSync(fd);}
 const actual=read(path);assert.deepEqual(actual,fixture);
 return {arch:process.arch,bytes:actual.length,stdout_sha:sha(actual),counts};
}
const x=execute('actual_rattle_040_main',join(dir,'actual-original-stdout.txt'),original);
const y=execute('source_mutant_040_main',join(dir,'actual-source-mutant-stdout.txt'),mutant);
assert.notEqual(x.stdout_sha,y.stdout_sha);
const N={wasm_sha:sha(prog),k10_sha:sha(ki),l2_scalar_sha:sha(ks),original:x,mutant:y,source_change:change,
 scope:'actual original main, iterators, Drop gates, arithmetic, exact literal/printing/lifecycle; host only ABI copying and WASI fd_write, not a general compiler'};
fs.writeFileSync(join(dir,'k19.json'),JSON.stringify(N,null,2)+'\n');console.log(JSON.stringify(N));
