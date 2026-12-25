'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const dir=process.argv[2];
function moduleFor(file){
  const bytes=fs.readFileSync(path.join(dir,file));
  assert.equal(WebAssembly.validate(bytes),true);
  const m=new WebAssembly.Module(bytes); assert.deepEqual(WebAssembly.Module.imports(m),[]);return m;
}
const observations={};
for(const [name,want,args] of [
  ['exact',27,Array.from({length:257},(_,i)=>i)],
  ['wrong',2,[0,1]],
  ['no_iter',3,[0]],
  ['first_miss',1,[0]],
  ['stride',27,[0,...Array.from({length:128},(_,i)=>2*i+1)]]
]){
  const primary=name==='exact'||name==='wrong';
  if(primary){
    const plain=moduleFor(name+'-plain.wasm');
    assert.deepEqual(WebAssembly.Module.exports(plain),['lent','main'].map(name=>({name,kind:'function'})));
    const p=new WebAssembly.Instance(plain).exports;
    assert.equal(p.main(),want);assert.equal(p.main(),want);
  }
  const m=moduleFor(name+(primary?'-trace':'')+'.wasm');
  assert.deepEqual(WebAssembly.Module.exports(m),['lent','main','trace_len','trace_at'].map(name=>({name,kind:'function'})));
  const t=new WebAssembly.Instance(m).exports;
  assert.equal(t.trace_len(),0);
  assert.throws(()=>t.trace_at(0),WebAssembly.RuntimeError);
  for(let replay=0;replay<2;replay++){
    const rc=t.main();assert.equal(rc,want); assert.equal(t.trace_len(),args.length);
    const rows=Array.from({length:t.trace_len()},(_,i)=>{const v=t.trace_at(i)>>>0;return [v&65535,v>>>16]});
    assert.deepEqual(rows,args.map(v=>[v,2]));
    for(const index of [-1,args.length,0x7fffffff]) assert.throws(()=>t.trace_at(index),WebAssembly.RuntimeError);
    observations[name]={return:rc,trace:rows};
  }
}
fs.writeFileSync(path.join(dir,'observations.json'),JSON.stringify(observations)+'\n');
console.log('source correct 27 (257 calls); native wrong-Some 2 (2 calls); untaken branches and stride controls verified, no external imports');

