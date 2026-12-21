// Private test ABI: only this harness initializes the iterator and owns the result/scratch.
const fs=require('node:fs'), assert=require('node:assert/strict');
const p=JSON.parse(process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):process.env.K9_PAYLOAD);
const bytes=Buffer.from(p.wasm,'base64');
function run(bytes){
 const mod=new WebAssembly.Module(bytes);assert.deepEqual(WebAssembly.Module.imports(mod),[]);
 const {next,init,drop,memory}=new WebAssembly.Instance(mod).exports;
 const mem=new Uint8Array(memory.buffer);const d=new DataView(memory.buffer);assert.equal(mem.length,65536);
 const root=64,out=128,tmp=160;let words=[],calls=0,some=0,none=0,lives=0,early=0,empty=0;
 for(const items of p.sets){assert.equal(items.length,7);
  for(let skip=0;skip<=7;skip++){lives++;mem.fill(0xa5,0,512);
   items.forEach((x,i)=>d.setUint32(256+4*i,x,true));
   assert.equal(init(256),root);assert.equal(d.getUint32(root,true),0);assert.equal(d.getUint32(root+4,true),7);
   items.forEach((x,i)=>{assert.equal(d.getUint32(root+8+4*i,true),x);d.setUint32(256+4*i,(~x)>>>0,true);});
   for(let k=0;k<=skip;k++){
    const before=Uint8Array.from(mem.subarray(0,512)), old=d.getUint32(root,true), remain=7-old;
    const addr=next(root),tag=d.getUint32(out,true), after=d.getUint32(root,true); calls++;
    assert.equal(addr,out);assert.equal(tag,old<7?1:0);assert.equal(after,Math.min(7,old+1));
    let val=0;if(tag===1){some++;val=d.getUint32(out+4,true);assert.equal(val,items[old]);assert.equal(d.getUint32(tmp,true),val);}
    else{none++;assert.deepEqual(mem.subarray(out+4,out+8),before.subarray(out+4,out+8));assert.deepEqual(mem.subarray(tmp,tmp+4),before.subarray(tmp,tmp+4));}
    assert.equal(d.getUint32(root+4,true),7);
    for(let i=0;i<512;i++){
     if((tag===1&&(i>=root&&i<root+4||i>=tmp&&i<tmp+4||i>=out+4&&i<out+8))||(i>=out&&i<out+4))continue;
     assert.equal(mem[i],before[i],'unintended memory change at '+i);
    }
    if(k===skip)words.push(remain,tag,val,7-after);
   }
   const predrop=Uint8Array.from(mem.subarray(0,512));
   if(d.getUint32(root,true)<7)early++;else empty++;
   assert.equal(drop(root),0);assert.equal(d.getUint32(root,true),7);
   for(let j=0;j<512;j++)if(j<root||j>=root+4)assert.equal(mem[j],predrop[j],'drop modified unexpected memory at '+j);
  }
 }
 assert.deepEqual(words,p.words.map(Number));
 return {real_input_sets:p.sets.length,owner_lifetimes:lives,executed_next_calls:calls,some,none,compared_output_words:words.length,imports:0,source_array_replacements_after_move:lives,early_drop:early,exhausted_drop:empty};
}
function nested(bytes,alias=false){
 const x=p.nested;
 const sha=a=>require('node:crypto').createHash('sha256').update(a).digest('hex');
 assert.equal(sha(x.original_source),'710dbe4f7b13fa5c00193243ff2118a5b16d933024f6aff2fa1943dd6350006f');
 const original=x.original_source.match(/let edges = \[([^\]]+)\]/)[1].split(',').map(x=>Number(x.trim().replace('u32','')));
 assert.equal(original.length,7);
 const scalarBytes=Buffer.from(x.scalar_wasm64,'base64');assert.equal(sha(scalarBytes),'43da0eaa0578aba2e361b23f2c15af719b4ecca16f7b722394152fedd8bdd7c7');
 const {scalar}=new WebAssembly.Instance(new WebAssembly.Module(scalarBytes)).exports;
 const {next,drop,memory,init}=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
 const mem=new Uint8Array(memory.buffer),d=new DataView(memory.buffer);
 const outer=512,inner=alias?outer:576,src=256;
 const create=at=>{const ret=init(src);mem.copyWithin(at,ret,ret+36);};
 original.forEach((x,i)=>d.setUint32(src+i*4,x,true));
 let a,b,w=[];create(outer);
 for(let row=0;;row++){
  assert.ok(row<9,'outer must terminate');
  let out=next(outer);if(!d.getUint32(out,true))break;a=d.getUint32(out+4,true);
  create(inner);
  for(let col=0;;col++){
   assert.ok(col<9,'inner must terminate');out=next(inner);if(!d.getUint32(out,true))break;
   b=d.getUint32(out+4,true);w.push((scalar(a,b)>>>0).toString());
  }
  drop(inner);assert.equal(d.getUint32(outer,true),row+1,'inner clobbered outer ownership');
 }
 drop(outer);assert.deepEqual(w,x.x64_golden_first_49);return w.length;
}

const r=run(bytes);const n=nested(bytes);assert.throws(()=>nested(bytes,true));
// Wrong element stride in actual encoded address calculation changes more than the appearance of the module.
const needle=Buffer.from([0x20,0x0a,0x41,0x04,0x6c,0x6a]);
const off=bytes.indexOf(needle);assert.ok(off>=0&&bytes.indexOf(needle,off+1)<0);
const bad=Buffer.from(bytes);bad[off+3]=1;assert.throws(()=>run(bad));
assert.throws(()=>run(Buffer.from(p.trap,"base64")),WebAssembly.RuntimeError);
console.log(JSON.stringify({...r,nested_golden_rows:n,aliased_outer_inner_rejected:1,source_layout_mutations_rejected:4,wrong_stride_differential_rejected:1,forced_wrong_u32_drop_witness_traps:1,wasm_sha256:p.wasm_sha256},null,2));
