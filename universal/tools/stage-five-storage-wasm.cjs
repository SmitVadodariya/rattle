"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const dir=process.argv[2];
async function main(){
 const data=fs.readFileSync(path.join(dir,"slots.wasm"));
 const evidence=JSON.parse(fs.readFileSync(path.join(dir,"memory-evidence.json")));
 assert.deepEqual(evidence.field_offsets,[0,4]);
 assert.deepEqual(evidence.accesses,["init field0 field1","store 0","load 0","load 4"]);
 assert.equal(evidence.private_memory_pages,1);assert.equal(evidence.frame_bytes,8);
 assert.equal(evidence.escapes,false);
 const memSize=Buffer.from([5,4,1,1,1,1]);
 assert(data.includes(memSize),"expected exact bounded memory section");
 let pos=8; const counts={load:0,store:0,code:0};
 const leb=()=>{let n=0,shift=0,b;do{assert(pos<data.length && shift<35);b=data[pos++];n+=(b&127)*2**shift;shift+=7;}while(b&128);return n;};
 while(pos<data.length){
   const kind=data[pos++],size=leb(),end=pos+size;assert(end<=data.length);
   if(kind!==10){pos=end;continue;}
   counts.code++;assert.equal(leb(),1);const bodySize=leb();assert.equal(pos+bodySize,end);
   assert.equal(leb(),1);assert(leb()>0);assert.equal(data[pos++],0x7f);
   while(pos<end){
      const op=data[pos++];
      if(op===0x0b){assert.equal(pos,end);break;}
      if(op===0x41 || op===0x20 || op===0x21){leb();continue;}
      if(op===0x71 || op===0x73)continue;
      if(op===0x28 || op===0x36){assert.equal(leb(),2);assert.equal(leb(),0);counts[op===0x28?"load":"store"]++;continue;}
      assert.fail("unexpected Wasm instruction "+op);
   }
 }
 assert.deepEqual(counts,{load:2,store:3,code:1});
 const mod=await WebAssembly.compile(data);
 assert.deepEqual(WebAssembly.Module.imports(mod),[]);
 assert.deepEqual(WebAssembly.Module.exports(mod),[{name:"slots",kind:"function"}]);
 const {slots}=(await WebAssembly.instantiate(mod)).exports;
 const x=slots(0,0xffffffff)>>>0;
 assert.equal(x,2779096485); assert.equal(slots(0xffffffff,0)>>>0,0);
 assert.equal(slots(0,0xffffffff)>>>0,x);
 const edge=[0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff];
 const out=[];
 for(const a of edge)for(const b of edge)out.push(slots(a,b)>>>0);
 let state=39;
 const next=()=>state=(Math.imul(state,1664525)+1013904223)>>>0;
 for(let i=0;i<4096;i++)out.push(slots(next(),next())>>>0);
 assert.equal(out.length,4265);
 const bytes=Buffer.from(out.join("\n")+"\n","ascii");
 assert(bytes.equals(fs.readFileSync(path.join(dir,"expected.txt"))));
 fs.writeFileSync(path.join(dir,"observed.txt"),bytes,{flag:"wx"});
}
main().catch(e=>{console.error(e);process.exitCode=1;});
