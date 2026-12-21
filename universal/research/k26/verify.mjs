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

function linkedCall(p,listing){
  const m=new WebAssembly.Module(read(p));
  const names=WebAssembly.Module.customSections(m,'name').map(x=>new Uint8Array(x));
  assert.equal(names.length,1);
  const b=names[0];
  let i=0;
  function u32(){
    let r=0;for(let n=0;n<5;n++){
      assert.ok(i<b.length);const x=b[i++];r+=(x&127)*(2**(7*n));if(!(x&128))return r;
    }throw Error('invalid u32 LEB');
  }
  const strings=new Map();
  while(i<b.length){
    const k=b[i++],n=u32(),end=i+n;assert.ok(end<=b.length);
    if(k===1){
      const f=u32();for(let x=0;x<f;x++){
        const idx=u32();const size=u32();assert.ok(i+size<=end);
        const key=new TextDecoder('utf-8',{fatal:true}).decode(b.subarray(i,i+size));i+=size;
        assert.ok(!strings.has(key));strings.set(key,idx);
      } assert.equal(i,end);
    }
    i=end;
  }
  const producer=strings.get('rooted_record_producer'), caller=strings.get('rooted_aggregate_entry');
  assert.ok(Number.isInteger(producer)&&Number.isInteger(caller)&&producer!==caller);
  const lis=read(listing).toString('utf8');
  const code=lis.split('<rooted_aggregate_entry>:')[1]?.split(/\n[0-9a-f]+ </)[0];
  assert.ok(code && new RegExp('\\bcall\\s+'+producer+'(?:\\s|$)').test(code));
  return {caller_index:caller,producer_index:producer};
}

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
    assert.equal(e,v==='original'?0:1);
    const sub=spawnSync(process.execPath,['--no-warnings',fileURLToPath(import.meta.url),'--case',path],{
      env:{},maxBuffer:16384,timeout:10000
    });
    if(sub.error)throw sub.error;
    assert.equal(sub.status,e,sub.stderr.toString());
    assert.equal(sub.stdout.length,0);
    assert.equal(sub.stderr.length,0);
    evidence.cases[v]={status:e,binary_sha:sha(read(path)),stdout:0,stderr:0,linked_call:linkedCall(path,join(b,v+'-disassembly.txt'))};
  }
  evidence.traps=[];
  for(const v of ['oob']){
    const child=spawnSync(process.execPath,['--no-warnings',fileURLToPath(import.meta.url),'--case',join(b,v+'.wasm')],{
      env:{},timeout:10000,encoding:'utf8'
    });
    if(child.error)throw child.error;
    assert.equal(child.status,1);
    assert.equal(child.stdout,'');
    assert.match(child.stderr,/RuntimeError: unreachable/);
    evidence.traps.push(v);
  }
  assert.notEqual(evidence.cases.original.binary_sha,evidence.cases.mutant.binary_sha);
  fs.writeFileSync(join(b,'k26.json'),JSON.stringify(evidence,null,2)+'\n');
  console.log(JSON.stringify(evidence));
}
