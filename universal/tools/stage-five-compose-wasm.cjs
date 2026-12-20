"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const dir=process.argv[2];
const read=n=>fs.readFileSync(path.join(dir,n));
function inspect(data){
 let pos=8;const sections=[],counts={loop:0,block:0,br:[],conditional:[],table:null,load:0,store:0};
 const leb=()=>{let n=0,shift=0,b;do{assert(pos<data.length && shift<35);b=data[pos++];n+=(b&127)*2**shift;shift+=7;}while(b&128);return n;};
 while(pos<data.length){
   const kind=data[pos++],size=leb(),end=pos+size;assert(end<=data.length);sections.push(kind);
   if(kind===5){assert.deepEqual(Array.from(data.subarray(pos,end)),[1,1,1,1]);pos=end;continue;}
   if(kind!==10){pos=end;continue;}
   assert.equal(leb(),1);const bodySize=leb();assert.equal(pos+bodySize,end);
   assert.equal(leb(),1);assert(leb()>0);assert.equal(data[pos++],0x7f);
   let depth=1;
   while(pos<end){
     const op=data[pos++];
     if(op===0x0b){assert(depth>0);if(--depth===0)assert.equal(pos,end);continue;}
     if(op===0x02 || op===0x03){assert.equal(data[pos++],0x40);depth++;counts[op===0x03?"loop":"block"]++;continue;}
     if(op===0x41 || op===0x20 || op===0x21){leb();continue;}
     if(op===0x28 || op===0x36){assert.equal(leb(),2);assert.equal(leb(),0);counts[op===0x28?'load':'store']++;continue;}
     if([0x71,0x73,0x49,0x45,0x6a].includes(op))continue;
     if(op===0x0c || op===0x0d){const target=leb();assert(target<depth);counts[op===0x0c?"br":"conditional"].push(target);continue;}
     if(op===0x0e){assert.equal(counts.table,null);assert.equal(leb(),2);counts.table=[leb(),leb(),leb()];assert(counts.table.every(x=>x<depth));continue;}
     assert.fail("unexpected Wasm instruction "+op);
   }
   assert.equal(depth,0);
 }
 assert.deepEqual(sections,[1,3,5,7,10]);
 assert.deepEqual(counts,{loop:1,block:5,br:[2,1,0],conditional:[1],table:[0,1,2],load:4,store:3});
 return counts;
}
async function instance(name){
 const data=read(name),shape=inspect(data),mod=await WebAssembly.compile(data);
 assert.deepEqual(WebAssembly.Module.imports(mod),[]);
 assert.deepEqual(WebAssembly.Module.exports(mod),[{name:"run",kind:"function"}]);
 return [(await WebAssembly.instantiate(mod)).exports.run,shape];
}
async function main(){
 const [run,shape]=await instance("compose.wasm"),[shorter]=await instance("shorter.wasm"),[moved]=await instance("moved.wasm");
 const evidence=JSON.parse(read("compose-evidence.json"));
 assert.equal(evidence.loop_bound,5);assert.deepEqual(evidence.field_offsets,[0,4]);
 assert.equal(evidence.sensitivity_only,false);
 assert.equal(JSON.parse(read("shorter-evidence.json")).sensitivity_only,true);
 assert.equal(JSON.parse(read("moved-evidence.json")).post_loop_write,4);
 assert.equal(run(0,0)>>>0,5);assert.equal(shorter(0,0)>>>0,1);
 const edge=[0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff];
 const out=[];let changedStorage=0;
 const compare=(a,b)=>{
   const v=run(a,b)>>>0,m=shorter(a,b)>>>0;
   const scalar=((((a^b)>>>0)%2147483648)^5)>>>0;
   assert.equal(m,(scalar^4^b)>>>0);
   const wrong=moved(a,b)>>>0;
   assert.equal(wrong,(a^scalar)>>>0);
   if(v!==wrong)changedStorage++;
   assert.equal(v!==wrong,a!==b);
   assert.notEqual(v,m);
   out.push(v);
 };
 for(const a of edge)for(const b of edge)compare(a,b);
 let state=39;
 const next=()=>state=(Math.imul(state,1664525)+1013904223)>>>0;
 for(let i=0;i<4096;i++)compare(next(),next());
 assert.equal(out.length,4265);
 assert(changedStorage>4200);
 const bytes=Buffer.from(out.join("\n")+"\n","ascii");
 assert(bytes.equals(read("expected.txt")));
 fs.writeFileSync(path.join(dir,"observed.txt"),bytes,{flag:"wx"});
 fs.writeFileSync(path.join(dir,"wasm-shape.json"),JSON.stringify({shape,shorter_different:out.length,wrong_storage_different:changedStorage},null,2)+"\n",{flag:"wx"});
}
main().catch(e=>{console.error(e);process.exitCode=1;});
