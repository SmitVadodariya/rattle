"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const dir=process.argv[2],read=n=>fs.readFileSync(path.join(dir,n));
const inputs=[0x10203040,0x11335577,0x77aa55cc,0x01234567,0x55667700,0xa5a5a5a5,0xe6e6ccbb];
function inspect(data,collapsed=false){
 let pos=8;const seen=[],op=[];
 const leb=(signed=false)=>{let n=0,s=0,b;do{assert(pos<data.length&&s<35);b=data[pos++];n+=(b&127)*2**s;s+=7;}while(b&128);return signed?(n-(b&64?2**s:0))>>>0:n;};
 while(pos<data.length){
   const kind=data[pos++],size=leb(),end=pos+size;assert(end<=data.length);seen.push(kind);
   if(kind===5){assert.deepEqual(Array.from(data.subarray(pos,end)),[1,1,1,1]);pos=end;continue;}
   if(kind!==10){pos=end;continue;}
   assert.equal(leb(),1);const body=leb();assert.equal(pos+body,end);
   assert.equal(leb(),0);
   while(pos<end){
     const k=data[pos++];
     if(k===0x41){op.push([k,leb(true)]);continue;}
     if(k===0x20){op.push([k,leb()]);continue;}
     if(k===0x04){op.push([k,data[pos++]]);continue;}
     if(k===0x28||k===0x36){op.push([k,leb(),leb()]);continue;}
     assert([0x0b,0x0f,0x4f,0x71,0x73,0x74].includes(k),"unsupported "+k);
     op.push([k]);
   }
 }
 assert.deepEqual(seen,[1,3,5,7,10]);
 // The only dynamic address calculation and load occur after this exact
 // dominating unsigned condition and all seven initializing writes.
 assert.deepEqual(op.slice(0,7),[[0x20,0],[0x41,7],[0x4f],[0x04,0x40],[0x41,4294967295],[0x0f],[0x0b]]);
 const stores=inputs.flatMap((n,i)=>[[0x41,4*i],[0x20,1],[0x41,n],[0x73],[0x36,2,0]]);
 assert.deepEqual(op.slice(7,7+stores.length),stores);
 assert.deepEqual(op.slice(7+stores.length),[
   ...(collapsed?[[0x41,0]]:[[0x20,0],[0x41,2],[0x74]]),[0x28,2,0],[0x41,2147483647],[0x71],[0x0b]]);
 return {guard:"unsigned idx < 7",fixedStores:7,elementLoads:1,extent:28,alignment:4,maximumOffset:24};
}
async function instance(name,collapsed=false){
 const b=read(name);const shape=inspect(b,collapsed);const m=await WebAssembly.compile(b);
 assert.deepEqual(WebAssembly.Module.imports(m),[]);
 assert.deepEqual(WebAssembly.Module.exports(m),[{name:"run",kind:"function"}]);
 return [(await WebAssembly.instantiate(m)).exports.run,shape];
}
async function main(){
 const [run,shape]=await instance("index.wasm"),[collapsed]=await instance("collapsed.wasm",true);
 const e=JSON.parse(read("index-evidence.json"));assert.equal(e.dynamic,true);assert.equal(e.rejection_before_any_access,true);
 assert.equal(JSON.parse(read("collapsed-evidence.json")).dynamic,false);
 const edge=[0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff];
 const idx=[0,1,2,3,4,5,6,7,8,255,0x7fffffff,0x80000000,0xffffffff];
 const out=[],seen=new Set();let admitted=0,rejected=0,changed=0;
 const apply=(a,b)=>{
   const v=run(a,b)>>>0,w=collapsed(a,b)>>>0;
   if(a<7){
     admitted++;seen.add(a);assert(v<=0x7fffffff);
     assert.equal(w,((b^inputs[0])&0x7fffffff)>>>0);
     assert.equal(v!==w,a!==0);
   }else{rejected++;assert.equal(v,0xffffffff);assert.equal(w,v);}
   if(v!==w)changed++;
   out.push(v);
 };
 for(const a of idx)for(const b of edge)apply(a,b);
 let state=39;
 const next=()=>state=(Math.imul(state,1664525)+1013904223)>>>0;
 for(let i=0;i<4096;i++){const a=next();apply(i%2?a:(a>>>4)%10,next());}
 assert.equal(out.length,4265);assert.equal(admitted,1563);assert.equal(rejected,2702);
 assert.equal(seen.size,7);assert(changed>1000);
 const bytes=Buffer.from(out.join("\n")+"\n","ascii");assert(bytes.equals(read("expected.txt")));
 fs.writeFileSync(path.join(dir,"observed.txt"),bytes,{flag:"wx"});
 fs.writeFileSync(path.join(dir,"wasm-shape.json"),JSON.stringify({shape,admitted,rejected,sensitivity_different:changed},null,2)+"\n",{flag:"wx"});
}
main().catch(e=>{console.error(e);process.exitCode=1;});
