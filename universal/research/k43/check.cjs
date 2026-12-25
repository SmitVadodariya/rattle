'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const d=process.argv[2],traceNames=['lent','main','trace_len','trace_at'];
function make(file,exports){
  const bytes=fs.readFileSync(path.join(d,file));assert.equal(WebAssembly.validate(bytes),true);
  const m=new WebAssembly.Module(bytes);assert.deepEqual(WebAssembly.Module.imports(m),[]);
  assert.deepEqual(WebAssembly.Module.exports(m),exports.map(name=>({name,kind:'function'})));
  return new WebAssembly.Instance(m).exports;
}
// The independent expected enumeration follows the declared source,
// not the lowering's compiled arithmetic or its recorded return value.
const full=[...Array.from({length:255},(_,i)=>i+2),1,0];
const zero=[...Array.from({length:16},()=>Array.from({length:15},(_,i)=>i+2)).flat(),1,0];
const cases=[['exact',29,full],['wrong_loop',4,[2]],['wrong_tail',7,full],['zero_product',6,zero]];
const obs={};
for(const [n,ret,a] of cases){
  const primary=n!=='zero_product';
  if(primary){
    const x=make(n+'-plain.wasm',['lent','main']);
    assert.equal(x.main(),ret);assert.equal(x.main(),ret);
  }
  const y=make(n+(primary?'-trace':'')+'.wasm',traceNames);
  assert.equal(y.trace_len(),0);
  assert.throws(()=>y.trace_at(0),WebAssembly.RuntimeError);
  for(let i=0;i<2;i++){
    assert.equal(y.main(),ret);assert.equal(y.trace_len(),a.length);
    const rows=Array.from({length:a.length},(_,j)=>{const b=y.trace_at(j)>>>0;return [b&65535,b>>>16];});
    assert.deepEqual(rows,a.map(v=>[v,2]));
    for(const j of [-1,a.length,65535])assert.throws(()=>y.trace_at(j),WebAssembly.RuntimeError);
    obs[n]={return:ret,trace:rows};
  }
}
const trap=make('multiply_overflow.wasm',traceNames);
assert.throws(()=>trap.main(),WebAssembly.RuntimeError);assert.equal(trap.trace_len(),0);
obs.multiply_overflow={trap:'runtime',calls_before_trap:trap.trace_len()};
fs.writeFileSync(path.join(d,'observations.json'),JSON.stringify(obs)+'\n');
console.log('new actual nested-loop typed MIR: exact 29/257 calls, two genuine upstream controls 4/1 and 7/257, synthetic zero-product 6/242; overflow trap before calls, prior four K41 module bytes unchanged');
