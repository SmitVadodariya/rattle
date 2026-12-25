'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const d=process.argv[2],X=['mix','main'],Y=[...X,'trace_len','trace_args','trace_result'];
function make(n,w){
  const b=fs.readFileSync(path.join(d,n));assert.equal(WebAssembly.validate(b),true);const m=new WebAssembly.Module(b);
  assert.deepEqual(WebAssembly.Module.imports(m),[]);assert.deepEqual(WebAssembly.Module.exports(m),w.map(name=>({name,kind:'function'})));
  return new WebAssembly.Instance(m).exports;
}
const in16=v=>v>=-32768&&v<=32767;
const ck=v=>{if(!in16(v))throw RangeError('strict i16 intermediate overflow');return v;};
function oracle(a,b){
  if(a===0&&(b< -128||b>127))throw RangeError('lossy narrowing');
  return a<b?ck(ck(a*3)-ck(b*2)):ck(ck(a*5)+ck(b*3));
}
function record(a,b){return [a,b,oracle(a,b)];}
const loop=[];
for(let a=-128;a<128;a++){
  for(let b=-8;b<9;b++)loop.push(record(a,b));
  loop.push(record(a,-128),record(a,127));
}
assert.equal(loop.length,4864);
const high=record(1,1000),low=record(-1,-1000);
const signed=(n,b)=>((n>>(b-1))&1)?n-(1<<b):n;
const summary={};
for(const [name,ret,rows] of [['exact',42,[...loop,high,low]],['swapped',4,[record(-8,-128)]],['wrong_high',5,[...loop,high]]]){
  const p=make(name+'-plain.wasm',X),t=make(name+'-trace.wasm',Y);
  assert.equal(p.main(),ret);assert.equal(p.main(),ret);assert.equal(t.trace_len(),0);
  for(let pass=0;pass<2;pass++){
    assert.equal(t.main(),ret);assert.equal(t.trace_len(),rows.length);
    const actual=Array.from({length:rows.length},(_,i)=>{const x=t.trace_args(i)>>>0;return [signed(x&255,8),signed(x>>>8,16),t.trace_result(i)]});
    assert.deepEqual(actual,rows);
    for(const i of [-1,rows.length,65535]){assert.throws(()=>t.trace_args(i),WebAssembly.RuntimeError);assert.throws(()=>t.trace_result(i),WebAssembly.RuntimeError);}
    const b=Buffer.alloc(actual.length*6);actual.forEach((r,i)=>r.forEach((x,j)=>b.writeInt16LE(x,6*i+j*2)));fs.writeFileSync(path.join(d,name+'.trace.i16le'),b);
  }
  summary[name]={return:ret,calls:rows.length,layout:'signed i16le a,b,result triples'};
}
for(const [tag,a,b] of [['narrow_pos',0,128],['narrow_neg',0,-129],['overflow_pos',1,16384],['overflow_neg',1,-10923]]){
  assert.throws(()=>oracle(a,b),RangeError);
  const p=make(tag+'-plain.wasm',X),t=make(tag+'-trace.wasm',Y);
  assert.throws(()=>p.main(),WebAssembly.RuntimeError);assert.throws(()=>t.main(),WebAssembly.RuntimeError);assert.equal(t.trace_len(),0);
  summary[tag]={trap:true,args:[a,b],completed_calls:0};
}
const p=make('exact-plain.wasm',X),t=make('exact-trace.wasm',Y);
const matrix=Buffer.alloc(65536*2);let total=0;
for(let a=-128;a<128;a++)for(let b=-128;b<128;b++){
 const v=p.mix(a,b);assert.equal(v,oracle(a,b));assert.equal(t.mix(a,b),v);matrix.writeInt16LE(v,2*((a+128)*256+b+128));total++;
}
fs.writeFileSync(path.join(d,'signed-domain.i16le'),matrix);
const highRows=[];let ok=0,faults=0;
for(let a=-128;a<128;a++){
 for(const b of [-32768,-20000,-16385,-16384,-10923,-10922,-129,-128,127,128,1000,10922,10923,16383,16384,20000,32767]){
  let v;try{v=oracle(a,b);}catch(e){
    assert(e instanceof RangeError);assert.throws(()=>p.mix(a,b),WebAssembly.RuntimeError);assert.throws(()=>t.mix(a,b),WebAssembly.RuntimeError);highRows.push([a,b,'trap']);faults++;continue;
  }
  assert.equal(p.mix(a,b),v);assert.equal(t.mix(a,b),v);highRows.push([a,b,v]);ok++;
 }
}
const bad=[[-129,0],[128,0],[0,-32769],[0,32768],[2147483647,0],[0,-2147483648]];
for(const args of bad){assert.throws(()=>p.mix(...args),WebAssembly.RuntimeError);assert.throws(()=>t.mix(...args),WebAssembly.RuntimeError);}
assert.equal(t.trace_len(),0);
fs.writeFileSync(path.join(d,'signed-boundary.json'),JSON.stringify(highRows)+'\n');
summary.helper={ordinary_pairs:total,boundary_values:ok,boundary_traps:faults,invalid_arguments:bad,matrix_order:'signed a=-128..127 outer, signed b=-128..127 inner; results i16le'};
fs.writeFileSync(path.join(d,'observations.json'),JSON.stringify(summary)+'\n');console.log(JSON.stringify(summary));
