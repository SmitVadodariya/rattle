import fs from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { WASI } from 'node:wasi';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
const read=p=>fs.readFileSync(p),sha=b=>createHash('sha256').update(b).digest('hex');
const [a,b]=process.argv.slice(2);
if(a==='--run'){
  const m=new WebAssembly.Module(read(b));
  const imports=WebAssembly.Module.imports(m).map(x=>x.module+'.'+x.name).sort();
  assert.deepEqual(imports,b.endsWith('observer.wasm')?['wasi_snapshot_preview1.fd_write','wasi_snapshot_preview1.proc_exit']:['wasi_snapshot_preview1.proc_exit']);
  assert.deepEqual(WebAssembly.Module.exports(m).map(x=>x.name+':'+x.kind).sort(),['_start:function','memory:memory']);
  const w=new WASI({version:'preview1',args:[],env:{},preopens:{},returnOnExit:true});
  const inst=new WebAssembly.Instance(m,w.getImportObject());
  assert.equal(inst.exports.memory.buffer instanceof SharedArrayBuffer,false);
  process.exitCode=w.start(inst);
} else {
  const out={arch:process.arch,engine:process.versions.v8,observer_sha:sha(read(join(b,'observer.wasm')))};
  assert.equal(read(join(a,'native.status')).toString().trim(),'0');
  assert.equal(read(join(a,'interpreter-result.txt')).toString().trim(),'returned 0');
  const native=new WebAssembly.Module(read(join(b,'geometry.wasm')));
  assert.deepEqual(WebAssembly.Module.imports(native),[]);
  const geom=new WebAssembly.Instance(native).exports;
  out.geometry=[geom.size(),geom.alignment(),geom.field()];
  assert.deepEqual(out.geometry,[64,64,0]);
  for(const k of ['observer','misaligned']){
    const child=spawnSync(process.execPath,['--no-warnings',fileURLToPath(import.meta.url),'--run',join(b,k+'.wasm')],{
      env:{},encoding:'utf8',timeout:10000
    });
    if(child.error)throw child.error;
    assert.equal(child.stdout,'');
    if(k==='observer'){
      assert.equal(child.status,0,child.stderr);
      assert.equal(child.stderr,'');out.observer_exit=child.status;
    }else{
      assert.equal(child.status,1);
      assert.match(child.stderr,/RuntimeError: unreachable/);
      out.misalignment='trapped before access';
    }
  }
  fs.writeFileSync(join(b,'k24.json'),JSON.stringify(out,null,2)+'\n');
  console.log(JSON.stringify(out));
}
