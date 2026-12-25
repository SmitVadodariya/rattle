'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const d=process.argv[2],X=['mix','adjust','main'],Y=[...X,'trace_len','trace_target','trace_args','trace_result'];
function make(n,w){
 const b=fs.readFileSync(path.join(d,n));assert.equal(WebAssembly.validate(b),true);
 const m=new WebAssembly.Module(b);assert.deepEqual(WebAssembly.Module.imports(m),[]);assert.deepEqual(WebAssembly.Module.exports(m),w.map(name=>({name,kind:'function'})));
 return new WebAssembly.Instance(m).exports;
}
function check(x,lo,hi){if(x<lo||x>hi)throw RangeError('strict width or cast');return x;}
const cu=x=>check(x,0,65535),ci=x=>check(x,-32768,32767);
function mix(a,b){
 return a<b?cu(cu(a*3)+cu(b*5)):cu(cu(a*7)+cu(b*11));
}
function adjust(a,b){
 const mag=Math.abs(a),part=ci(mix(mag,b));
 return a<0?ci(ci(a*2)-part):ci(part+ci(a*3));
}
// Independent call-edge model in successful return order. IDs 0=leaf,1=bridge.
function both(a,b){return [[0,Math.abs(a),b,mix(Math.abs(a),b)],[1,a,b,adjust(a,b)]];}
const loop=[];for(let a=-128;a<128;a++){
 for(let b=0;b<17;b++)loop.push(...both(a,b));
 loop.push(...both(a,513));
}
assert.equal(loop.length,9216);
const tail=both(-2,513),direct=[0,2,513,2571];
const summary={};
function obs(t){
 return Array.from({length:t.trace_len()},(_,i)=>{const id=t.trace_target(i),bits=t.trace_args(i)>>>0,a=bits&255,b=bits>>>8;return [id,id===1&&a>=128?a-256:a,b,t.trace_result(i)]});
}
function save(name,t,want){
 const rows=obs(t);assert.deepEqual(rows,want);
 for(const ix of [-1,rows.length,65535])for(const fn of ['trace_target','trace_args','trace_result'])assert.throws(()=>t[fn](ix),WebAssembly.RuntimeError);
 const data=Buffer.alloc(rows.length*16);rows.forEach((r,i)=>r.forEach((v,j)=>data.writeInt32LE(v,i*16+j*4)));fs.writeFileSync(path.join(d,name+'.trace.i32le'),data);
}
for(const [tag,ret,rows] of [['exact',51,[...loop,...tail,direct]],['wrong_route',4,both(0,0)],['wrong_tail',5,[...loop,...tail]]]){
 const p=make(tag+'-plain.wasm',X),t=make(tag+'-trace.wasm',Y);
 assert.equal(p.main(),ret);assert.equal(p.main(),ret);assert.equal(t.trace_len(),0);
 for(let i=0;i<2;i++){assert.equal(t.main(),ret);save(tag,t,rows);}
 summary[tag]={return:ret,total_completed_edges:rows.length,leaf_edges:rows.filter(r=>r[0]===0).length,bridge_edges:rows.filter(r=>r[0]===1).length};
}
for(const [tag,a,b,rows] of [['cast_fault',1,7000,[[0,1,7000,35003]]],['leaf_overflow',1,14000,[]],['bridge_overflow',127,6477,[[0,127,6477,32766]]]]){
 assert.throws(()=>adjust(a,b),RangeError);
 const p=make(tag+'-plain.wasm',X),t=make(tag+'-trace.wasm',Y);
 for(let i=0;i<2;i++){assert.throws(()=>p.main(),WebAssembly.RuntimeError);assert.throws(()=>t.main(),WebAssembly.RuntimeError);save(tag,t,rows);}
 summary[tag]={trap:true,args:[a,b],total_completed_edges:rows.length,leaf_edges:rows.length,bridge_edges:0};
}
const p=make('exact-plain.wasm',X),t=make('exact-trace.wasm',Y);
const u=Buffer.alloc(65536*2),v=Buffer.alloc(65536*2);
for(let a=0;a<256;a++)for(let b=0;b<256;b++){
 const x=p.mix(a,b),y=p.adjust(a-128,b);assert.equal(x,mix(a,b));assert.equal(t.mix(a,b),x);assert.equal(y,adjust(a-128,b));assert.equal(t.adjust(a-128,b),y);
 u.writeUInt16LE(x,2*(a*256+b));v.writeInt16LE(y,2*(a*256+b));
}
assert.equal(t.trace_len(),0);
fs.writeFileSync(path.join(d,'leaf-grid.u16le'),u);fs.writeFileSync(path.join(d,'bridge-grid.i16le'),v);
const border=[];const count={mix:{pass:0,trap:0},adjust:{pass:0,trap:0}};
for(let a=0;a<256;a++)for(const b of [0,17,513,3000,5957,6477,6553,6554,7000,13107,13108,14000,65535]){
 for(const [name,x,oracle] of [['mix',a,mix],['adjust',a-128,adjust]]){
  let want;try{want=oracle(x,b);}catch(e){assert(e instanceof RangeError);assert.throws(()=>p[name](x,b),WebAssembly.RuntimeError);assert.throws(()=>t[name](x,b),WebAssembly.RuntimeError);border.push([name,x,b,'trap']);count[name].trap++;continue;}
  const got=p[name](x,b);assert.equal(got,want);assert.equal(t[name](x,b),got);count[name].pass++;border.push([name,x,b,got]);
 }
}
let invalid=0;
for(const [n,as] of [['mix',[[-1,0],[256,0],[0,-1],[0,65536],[65535,1]]],['adjust',[[-129,0],[128,0],[0,-1],[0,65536],[2147483647,0]]]])for(const args of as){assert.throws(()=>p[n](...args),WebAssembly.RuntimeError);assert.throws(()=>t[n](...args),WebAssembly.RuntimeError);invalid++;}
assert.equal(t.trace_len(),0);
fs.writeFileSync(path.join(d,'boundary-observations.json'),JSON.stringify(border)+'\n');
summary.helper_grids={leaf_pairs:65536,bridge_pairs:65536,boundaries:count,invalid_abi:invalid,leaf_order:'a 0..255 outer, b 0..255 inner; u16le',bridge_order:'a -128..127 outer, b 0..255 inner; i16le',trace_layout:'i32le callee ID 0 leaf/1 bridge, argument a, argument b, result; completed-call order'};
fs.writeFileSync(path.join(d,'observations.json'),JSON.stringify(summary)+'\n');console.log(JSON.stringify(summary));
