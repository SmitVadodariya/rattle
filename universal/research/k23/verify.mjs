import fs from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { WASI } from 'node:wasi';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const read=p=>fs.readFileSync(p);
const sha=b=>createHash('sha256').update(b).digest('hex');
const [a,b]=process.argv.slice(2);
const ONLY=[{module:'wasi_snapshot_preview1',name:'proc_exit',kind:'function'}];
if(a==='--case'){
  const m=new WebAssembly.Module(read(b));
  assert.deepEqual(WebAssembly.Module.imports(m),ONLY);
  assert.deepEqual(WebAssembly.Module.exports(m).map(x=>x.name+':'+x.kind).sort(),['_start:function','memory:memory']);
  const wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},returnOnExit:true});
  const inst=new WebAssembly.Instance(m,wasi.getImportObject());
  assert.equal(inst.exports.memory.buffer instanceof SharedArrayBuffer,false);
  assert.equal(inst.exports.memory.buffer.byteLength,131072);
  process.exitCode=wasi.start(inst);
} else {
  const evidence={arch:process.arch,engine:process.versions.v8,imports:ONLY,cases:{}};
  for(const v of ['original','mutant']){
    const path=join(b,v+'.wasm');
    const e=Number(read(join(a,'native-'+v+'.status')).toString());
    assert.equal(e,v==='original'?7:0);
    const sub=spawnSync(process.execPath,['--no-warnings',fileURLToPath(import.meta.url),'--case',path],{
      env:{},maxBuffer:16384,timeout:10000
    });
    if(sub.error)throw sub.error;
    assert.equal(sub.status,e,sub.stderr.toString());
    assert.equal(sub.stdout.length,0);
    assert.equal(sub.stderr.length,0);
    evidence.cases[v]={status:e,binary_sha:sha(read(path)),stdout:0,stderr:0};
  }
  const geometry=read(join(b,'geometry.wasm'));
  const mod=new WebAssembly.Module(geometry);
  assert.deepEqual(WebAssembly.Module.imports(mod),[]);
  const {size,alignment,field_0,field_1}=new WebAssembly.Instance(mod).exports;
  evidence.geometry={size:size(),align:alignment(),offsets:[field_0(),field_1()],geometry_sha:sha(geometry)};
  assert.deepEqual([evidence.geometry.size,evidence.geometry.align,...evidence.geometry.offsets],[32,16,16,0]);
  assert.notEqual(evidence.cases.original.binary_sha,evidence.cases.mutant.binary_sha);
  fs.writeFileSync(join(b,'k21.json'),JSON.stringify(evidence,null,2)+'\n');
  console.log(JSON.stringify(evidence));
}
