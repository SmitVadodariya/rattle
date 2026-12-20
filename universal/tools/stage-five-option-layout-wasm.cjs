"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const dir=process.argv[2],read=n=>fs.readFileSync(path.join(dir,n));
function inspect(data,fault=false){
 let pos=8;const seen=[],op=[];
 const leb=(signed=false)=>{let n=0,shift=0,b;do {
   assert(pos<data.length && shift<35);b=data[pos++];n+=(b&127)*2**shift;shift+=7;
 }while(b&128);return signed?(n-(b&64?2**shift:0))>>>0:n;};
 while(pos<data.length){
   const kind=data[pos++],size=leb(),end=pos+size;assert(end<=data.length);seen.push(kind);
   if(kind===5){assert.deepEqual(Array.from(data.subarray(pos,end)),[1,1,1,1]);pos=end;continue;}
   if(kind!==10){pos=end;continue;}
   assert.equal(leb(),1);const bodySize=leb();assert.equal(pos+bodySize,end);
   assert.equal(leb(),1);assert.equal(leb(),1);assert.equal(data[pos++],0x7f);
   while(pos<end){
     const k=data[pos++];
     if(k===0x41){op.push([k,leb(true)]);continue;}
     if([0x20,0x21,0x0c].includes(k)){op.push([k,leb()]);continue;}
     if(k===0x02||k===0x04){op.push([k,data[pos++]]);continue;}
     if(k===0x28||k===0x36){op.push([k,leb(),leb()]);continue;}
     if(k===0x0e){assert.equal(leb(),2);op.push([k,leb(),leb(),leb()]);continue;}
     assert([0x00,0x0b,0x05,0x71,0x45,0x73].includes(k),"unsupported "+k);
     op.push([k]);
   }
 }
 assert.deepEqual(seen,[1,3,5,7,10]);
 // Once loaded, all 32 tag bits go to br_table. Only Some accesses offset 4.
 const dispatch=op.findIndex(i=>i[0]===0x0e);
 assert(dispatch>0);
 assert.deepEqual(op.slice(dispatch-1),[[0x20,2],[0x0e,0,1,2],[0x0b],[0x41,2654435769],[0x0c,2],
   [0x0b],[0x41,4],[0x28,2,0],[0x41,2779096485],[0x73],[0x0c,1],[0x0b],[0x00],[0x0b],[0x0b]]);
 assert.deepEqual(op.slice(0,dispatch-1),[[0x20,0],[0x41,1],[0x71],[0x45],[0x04,0x40],
   [0x41,0],[0x41,fault?257:1],[0x36,2,0],[0x41,4],[0x20,1],[0x36,2,0],[0x05],
   [0x41,0],[0x41,fault?256:0],[0x36,2,0],[0x0b],[0x41,0],[0x28,2,0],[0x21,2],
   [0x02,0x7f],[0x02,0x40],[0x02,0x40],[0x02,0x40]]);
 return {tagBytes:4,tagLoads:1,payloadLoadsOnlySome:1,switch:[0,1,2],badTagUnreachable:1};
}
async function instantiate(name,fault=false){
 const bytes=read(name),shape=inspect(bytes,fault),mod=await WebAssembly.compile(bytes);
 assert.deepEqual(WebAssembly.Module.imports(mod),[]);
 assert.deepEqual(WebAssembly.Module.exports(mod),[{name:"run",kind:"function"}]);
 const {run}=(await WebAssembly.instantiate(mod)).exports;
 return [run,shape];
}
async function main(){
 const [run,shape]=await instantiate("option.wasm"),[fault]=await instantiate("invalid-tags.wasm",true);
 const e=JSON.parse(read("option-evidence.json"));
 assert.equal(e.tag_bytes,4);assert.equal(e.payload_only_in_some,true);assert.equal(e.fault_injection,false);
 for(const a of [0,1])assert.throws(()=>fault(a,0xffffffff),WebAssembly.RuntimeError);
 const e2=JSON.parse(read("invalid-evidence.json"));assert.equal(e2.fault_injection,true);
 assert.equal(run(0,0xffffffff)>>>0,0x5a5a5a5a);
 assert.equal(run(1,0)>>>0,0x9e3779b9);
 assert.equal(run(0,0)>>>0,0xa5a5a5a5);
 const edge=[0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff];
 const out=[];
 for(const a of edge)for(const b of edge)out.push(run(a,b)>>>0);
 let state=39;
 const next=()=>state=(Math.imul(state,1664525)+1013904223)>>>0;
 for(let i=0;i<4096;i++)out.push(run(next(),next())>>>0);
 assert.equal(out.length,4265);
 const bytes=Buffer.from(out.join("\n")+"\n","ascii");
 assert(bytes.equals(read("expected.txt")));
 fs.writeFileSync(path.join(dir,"observed.txt"),bytes,{flag:"wx"});
 fs.writeFileSync(path.join(dir,"wasm-shape.json"),JSON.stringify({shape,rejected_high_tags:[256,257]},null,2)+"\n",{flag:"wx"});
}
main().catch(e=>{console.error(e);process.exitCode=1;});
