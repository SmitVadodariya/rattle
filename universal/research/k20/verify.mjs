import fs from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { WASI } from 'node:wasi';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const [originalPath,mutantPath,dir]=process.argv.slice(2);
const sha=b=>createHash('sha256').update(b).digest('hex');
const read=p=>fs.readFileSync(p);
const EXPECTED={
  original:'9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da',
  mutant:'2635865846b1b35eb18e23cff634087dbe744025dbc2c4dca8e71dbb09ec88ec'
};
if(process.argv[2]==='--launch'){
  const [cmdPath,dest] = process.argv.slice(3,5);
  const m=new WebAssembly.Module(read(cmdPath));
  assert.deepEqual(WebAssembly.Module.imports(m),[{module:'wasi_snapshot_preview1',name:'fd_write',kind:'function'}]);
  assert.deepEqual(WebAssembly.Module.exports(m).map(i=>i.name+':'+i.kind).sort(),['_start:function','memory:memory']);
  const fd=fs.openSync(dest,'wx');
  try{
    const wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},stdout:fd,returnOnExit:true});
    const i=new WebAssembly.Instance(m,wasi.getImportObject());
    assert.equal(i.exports.memory.buffer instanceof SharedArrayBuffer,false);
    assert.equal(i.exports.memory.buffer.byteLength,262144);
    assert.equal(wasi.start(i),0);
  }finally{fs.closeSync(fd);}
} else {
  const results={};
  for(const [name,path] of [['original',originalPath],['mutant',mutantPath]]){
    const exp=read(path);
    assert.equal(sha(exp),EXPECTED[name]);
    const wasm=join(dir,name+'.wasm'), dest=join(dir,name+'-stdout.txt');
    const sub=spawnSync(process.execPath,['--no-warnings',fileURLToPath(import.meta.url),'--launch',wasm,dest],{
      env:{},encoding:'utf8', timeout:10000
    });
    if(sub.error)throw sub.error;
    assert.equal(sub.status,0,sub.stderr);
    const b=read(dest);
    assert.deepEqual(b,exp);
    const ls=b.toString('ascii').split('\n');
    assert.equal(ls.pop(),'');
    assert.equal(ls.length,65585);
    results[name]={program_sha:sha(read(wasm)),stdout_sha:sha(b),bytes:b.length,lines:ls.length};
  }
  const a=read(join(dir,'original-stdout.txt')).toString().split('\n');
  const b=read(join(dir,'mutant-stdout.txt')).toString().split('\n');
  assert.equal(a.findIndex((line,idx)=>line!==b[idx]),49);
  assert.equal(a.filter((line,idx)=>line!==b[idx]).length,65536);
  const r={arch:process.arch,engine:process.versions.v8,imports:['wasi_snapshot_preview1.fd_write'],
    exports:['_start','memory'],host_copies:0,memories:1,shared_with_threads:false,
    source_mutation:'LCG seed 39 -> 40 (already compiled independently in K19)',first_change:50,
    changed_lines:65536,solutions:results
  };
  fs.writeFileSync(join(dir,'k20.json'),JSON.stringify(r,null,2)+'\n');
  console.log(JSON.stringify(r));
}
