'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const d=process.argv[2],X=['sum','main'],Y=[...X,'trace_len','trace_edge','trace_args','trace_result'];
function make(n,w){
 const bytes=fs.readFileSync(path.join(d,n));assert.equal(WebAssembly.validate(bytes),true);const m=new WebAssembly.Module(bytes);
 assert.deepEqual(WebAssembly.Module.imports(m),[]);assert.deepEqual(WebAssembly.Module.exports(m),w.map(name=>({name,kind:'function'})));return new WebAssembly.Instance(m).exports;
}
const tri=n=>n*(n+1)/2;const oracle=(n,b)=>{const x=tri(n)+b;if(x>65535)throw RangeError('strict recursive sum overflow');return x;};
function edges(n,b){const a=[];for(let r=0;r<n;r++)a.push([0,r,b,oracle(r,b)]);a.push([1,n,b,oracle(n,b)]);return a;}
const loop=[];for(let n=0;n<64;n++){loop.push(...edges(n,0),...edges(n,7),...edges(n,65535-tri(n)));}
const all=[...loop,...edges(255,32895),...edges(13,19)];assert.equal(all.length,6510);
function capture(tag,t,expected){
 const rows=Array.from({length:t.trace_len()},(_,i)=>{const x=t.trace_args(i)>>>0;return [t.trace_edge(i),x&255,x>>>8,t.trace_result(i)]});
 assert.deepEqual(rows,expected);
 for(const i of [-1,rows.length,65535])for(const n of ['trace_edge','trace_args','trace_result'])assert.throws(()=>t[n](i),WebAssembly.RuntimeError);
 const bytes=Buffer.alloc(rows.length*8);rows.forEach((row,i)=>row.forEach((x,j)=>bytes.writeUInt16LE(x,i*8+j*2)));
 fs.writeFileSync(path.join(d,tag+'.trace.u16le'),bytes);
}
const summary={};
for(const [tag,v,rows] of [['exact',61,all],['wrong_first',4,edges(0,1)],['wrong_tail',8,all]]){
 const p=make(tag+'-plain.wasm',X),t=make(tag+'-trace.wasm',Y);assert.equal(t.trace_len(),0);
 for(let pass=0;pass<2;pass++){assert.equal(p.main(),v);assert.equal(t.main(),v);capture(tag,t,rows);}
 summary[tag]={return:v,completed_edges:rows.length,completed_recursive:rows.filter(r=>r[0]===0).length,completed_driver:rows.filter(r=>r[0]===1).length};
}
for(const [tag,n,b,rows] of [['overflow_max',255,32896,Array.from({length:255},(_,r)=>[0,r,32896,oracle(r,32896)])],['overflow_inner',2,65535,[[0,0,65535,65535]]]]){
 assert.throws(()=>oracle(n,b),RangeError);const p=make(tag+'-plain.wasm',X),t=make(tag+'-trace.wasm',Y);
 for(let pass=0;pass<2;pass++){assert.throws(()=>p.main(),WebAssembly.RuntimeError);assert.throws(()=>t.main(),WebAssembly.RuntimeError);capture(tag,t,rows);}
 summary[tag]={trap:true,n,bias:b,completed_edges:rows.length,completed_recursive:rows.length,completed_driver:0};
}
const p=make('exact-plain.wasm',X),t=make('exact-trace.wasm',Y),grid=Buffer.alloc(65536*2);
for(let n=0;n<256;n++)for(let b=0;b<256;b++){const v=p.sum(n,b);assert.equal(v,oracle(n,b));assert.equal(t.sum(n,b),v);grid.writeUInt16LE(v,2*(n*256+b));}
assert.equal(t.trace_len(),0);fs.writeFileSync(path.join(d,'recursive-grid.u16le'),grid);
const border=[];let pass=0,trap=0;
for(let n=0;n<256;n++){
 const max=65535-tri(n);
 for(const b of new Set([0,7,32895,32896,max,Math.min(max+1,65535),65535])){
    let expected;try{expected=oracle(n,b);}catch(e){assert(e instanceof RangeError);assert.throws(()=>p.sum(n,b),WebAssembly.RuntimeError);assert.throws(()=>t.sum(n,b),WebAssembly.RuntimeError);border.push([n,b,'trap']);trap++;continue;}
    const v=p.sum(n,b);assert.equal(v,expected);assert.equal(t.sum(n,b),v);border.push([n,b,v]);pass++;
 }
}
const invalid=[[-1,0],[256,0],[65535,0],[0,-1],[0,65536],[2147483647,0]];
for(const a of invalid){assert.throws(()=>p.sum(...a),WebAssembly.RuntimeError);assert.throws(()=>t.sum(...a),WebAssembly.RuntimeError);}
assert.equal(t.trace_len(),0);
const g=make('rank-diagnostic.wasm',['probe_rank']);
let guardGood=0,guardBad=0;
for(let parent=1;parent<256;parent++){for(const bias of [0,1,65535]){assert.equal(g.probe_rank(parent,parent-1,bias,bias),1);guardGood++;}}
for(const [a,b,c,e] of [[0,0,0,0],[0,255,0,0],[5,5,0,0],[5,6,0,0],[5,3,0,0],[5,4,0,1],[-1,0,0,0],[1,0,65536,65536]]){assert.throws(()=>g.probe_rank(a,b,c,e),WebAssembly.RuntimeError);guardBad++;}
fs.writeFileSync(path.join(d,'recursion-boundary.json'),JSON.stringify(border)+'\n');
summary.helper={ordinary_pairs:65536,boundary_pass:pass,boundary_traps:trap,invalid_abi:invalid.length,rank_diagnostic_valid:guardGood,rank_diagnostic_traps:guardBad,trace_layout:'u16le edge ID 0 self/1 main, n, bias, result, in completed order',matrix_order:'n outer 0..255, bias inner 0..255; u16le'};
fs.writeFileSync(path.join(d,'observations.json'),JSON.stringify(summary)+'\n');console.log(JSON.stringify(summary));
