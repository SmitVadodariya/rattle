'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const dir=process.argv[2],X=['mix','main'],Y=[...X,'trace_len','trace_args','trace_result'];
function moduleFor(name,exp){
  const bytes=fs.readFileSync(path.join(dir,name));assert.equal(WebAssembly.validate(bytes),true);
  const m=new WebAssembly.Module(bytes);assert.deepEqual(WebAssembly.Module.imports(m),[]);
  assert.deepEqual(WebAssembly.Module.exports(m),exp.map(name=>({name,kind:'function'})));
  return new WebAssembly.Instance(m).exports;
}
const expected=(a,b)=>a<b?a*3+b*5:a*7+b*11;
const loop=[];for(let a=0;a<256;a++){for(let b=0;b<17;b++)loop.push([a,b,expected(a,b)]);loop.push([a,513,expected(a,513)]);}
const high=[2,513,2571],low=[255,3,1818];
assert.equal(loop.length,4608);
const controls=[['exact',33,[...loop,high,low]],['swapped',4,[[0,0,0],[1,0,7]]],['wrong_high',5,[...loop,high]]];
const summary={};
for(const [n,want,rows] of controls){
  const plain=moduleFor(n+'-plain.wasm',X);
  assert.equal(plain.main(),want);assert.equal(plain.main(),want);
  const t=moduleFor(n+'-trace.wasm',Y);assert.equal(t.trace_len(),0);
  assert.throws(()=>t.trace_args(0),WebAssembly.RuntimeError);
  assert.throws(()=>t.trace_result(0),WebAssembly.RuntimeError);
  for(let pass=0;pass<2;pass++){
    assert.equal(t.main(),want);assert.equal(t.trace_len(),rows.length);
    const obs=Array.from({length:rows.length},(_,i)=>{const arg=t.trace_args(i)>>>0;return [arg&255,arg>>>8,t.trace_result(i)];});
    assert.deepEqual(obs,rows);
    for(const i of [-1,rows.length,65535]){
      assert.throws(()=>t.trace_args(i),WebAssembly.RuntimeError);
      assert.throws(()=>t.trace_result(i),WebAssembly.RuntimeError);
    }
    const data=Buffer.alloc(obs.length*6);
    obs.forEach((row,i)=>row.forEach((v,j)=>data.writeUInt16LE(v,6*i+2*j)));
    fs.writeFileSync(path.join(dir,n+'.trace.u16le'),data);
  }
  summary[n]={exit:want,call_count:rows.length,trace_layout:'consecutive u16le argument a, argument b, result'};
}
const p=moduleFor('exact-plain.wasm',X),t=moduleFor('exact-trace.wasm',Y);
const all=Buffer.alloc(65536*2);let checks=0;
for(let a=0;a<256;a++)for(let b=0;b<256;b++){
  const v=p.mix(a,b);assert.equal(v,expected(a,b));assert.equal(t.mix(a,b),v);
  all.writeUInt16LE(v,2*(a*256+b));checks++;
}
fs.writeFileSync(path.join(dir,'helper-domain.u16le'),all);
const rows=[];let ok=0,fault=0;
for(let a=0;a<256;a++){
  const hi=Math.floor((65535-3*a)/5);
  for(const b of new Set([256,513,2047,8191,hi,hi+1,65535])){
    const e=expected(a,b);
    if(e>65535){assert.throws(()=>p.mix(a,b),WebAssembly.RuntimeError);assert.throws(()=>t.mix(a,b),WebAssembly.RuntimeError);rows.push([a,b,'trap']);fault++;}
    else{const v=p.mix(a,b);assert.equal(v,e);assert.equal(t.mix(a,b),v);rows.push([a,b,v]);ok++;}
  }
}
const bad=[[-1,1],[256,0],[65535,0],[1,-1],[1,65536],[0,2147483647]];
for(const args of bad){assert.throws(()=>p.mix(...args),WebAssembly.RuntimeError);assert.throws(()=>t.mix(...args),WebAssembly.RuntimeError);}
assert.equal(t.trace_len(),0); // external guarded helpers do not log main calls
fs.writeFileSync(path.join(dir,'helper-high.json'),JSON.stringify(rows)+'\n');
summary.helper={ordinary_pairs:checks,pair_encoding:'a outer 0..255, b inner 0..255; actual consecutive u16le output',boundary_values:ok,boundary_traps:fault,invalid_abi:bad};
fs.writeFileSync(path.join(dir,'observations.json'),JSON.stringify(summary)+'\n');
console.log(JSON.stringify(summary));
