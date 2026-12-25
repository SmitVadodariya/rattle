'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs');
const p=process.argv[2],read=name=>new WebAssembly.Module(fs.readFileSync(p+'/'+name+'.wasm'));
const dual=read('dual'),observer=read('observer');
for(const m of [dual,observer])assert.deepEqual(WebAssembly.Module.imports(m),[]);
assert.deepEqual(WebAssembly.Module.exports(dual),[{name:'lent',kind:'function'}]);
assert.deepEqual(WebAssembly.Module.exports(observer),[{name:'lent',kind:'function'},{name:'observed_calls',kind:'function'}]);
const d=new WebAssembly.Instance(dual).exports,o=new WebAssembly.Instance(observer).exports;
assert.equal(o.observed_calls(),0);
const result={plain:[],observer:[]};
for(let v=256;v>=0;v--){
  const a=d.lent(v),b=o.lent(v),calls=o.observed_calls();
  assert.equal(a,2);assert.equal(b,a);assert.equal(calls,2);
  result.plain.push([v,a]);result.observer.push([v,b,calls]);
}
for(const x of [-1,257,65536])for(const f of [d.lent,o.lent])assert.throws(()=>f(x),WebAssembly.RuntimeError);
assert.equal(o.lent(0),2);assert.equal(o.observed_calls(),2);
assert.equal(o.lent(256),2);assert.equal(o.observed_calls(),2);
fs.writeFileSync(p+'/observations.json',JSON.stringify(result)+'\n');
console.log('257 plain and 257 observer domain inputs, two executed calls per observer input, all exact; six invalid controls trap; state resets.');
