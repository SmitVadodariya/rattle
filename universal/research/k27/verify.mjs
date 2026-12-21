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

function linkedCalls(p,listing,closure){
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
  const lis=read(listing).toString('utf8');
  const edges=[];
  for(const {item_id,calls} of closure.functions){
    const sym='rattle_fn_'+item_id;
    const caller=strings.get(sym);
    assert.ok(Number.isInteger(caller));
    const code=lis.split('<'+sym+'>:')[1]?.split(/\n[0-9a-f]+ </)[0];
    assert.ok(code);
    const actual=[...code.matchAll(/\bcall\s+([0-9]+)\b/g)].map(x=>Number(x[1])).sort((a,b)=>a-b);
    assert.doesNotMatch(code,/\bcall_indirect\b/);
    const expected=calls.map(x=>strings.get('rattle_fn_'+x.callee)).sort((a,b)=>a-b);
    assert.ok(expected.every(x=>Number.isInteger(x)&&x!==caller));
    assert.deepEqual(actual,expected);
    for(const callee of expected) edges.push([caller,callee]);
  }
  return edges;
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
  const evidence={arch:process.arch,node:process.versions.node,engine:process.versions.v8,imports:ONLY,cases:{}};
  const closures=JSON.parse(read(join(b,'closures.json')));
  const cases={'frugal-original':42,'frugal-mutant':40,levels:7};
  for(const [v,expected] of Object.entries(cases)){
    const p=join(b,v+'.wasm');
    assert.equal(read(join(a,v+'-native.status'),'utf8').toString(),expected+'\n');
    assert.equal(read(join(a,v+'-interpreter.status'),'utf8').toString(),'returned '+expected+'\n');
    const sub=spawnSync(process.execPath,['--no-warnings',fileURLToPath(import.meta.url),'--case',p],{
      env:{},maxBuffer:16384,timeout:10000
    });
    if(sub.error)throw sub.error;
    assert.equal(sub.status,expected,sub.stderr.toString());
    assert.equal(sub.stdout.length,0);
    assert.equal(sub.stderr.length,0);
    evidence.cases[v]={status:expected,bytes:read(p).length,binary_sha:sha(read(p)),stdout:0,stderr:0,linked_edges:linkedCalls(p,join(b,v+'-disassembly.txt'),closures[v])};
  }
  assert.notEqual(evidence.cases['frugal-original'].binary_sha,evidence.cases['frugal-mutant'].binary_sha);
  fs.writeFileSync(join(b,'k27.json'),JSON.stringify(evidence,null,2)+'\n');
  console.log(JSON.stringify(evidence));
}
