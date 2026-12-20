"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const dir=process.argv[2];
async function run(){
 const bytes=fs.readFileSync(path.join(dir,"call.wasm"));
 const code=Buffer.from([0x20,0,0x20,1,0x10,0,0x0b]);
 assert(bytes.includes(code),"no direct call instruction in emitted caller");
 const bin=await WebAssembly.compile(bytes);
 assert.deepEqual(WebAssembly.Module.imports(bin),[]);
 assert.deepEqual(WebAssembly.Module.exports(bin),[{name:"invoke",kind:"function"}]);
 const {invoke}=await WebAssembly.instantiate(bin).then(x=>x.exports);
 assert.equal(invoke(0xffffffff,2)>>>0,1);
 const edge=[0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff],out=[];
 let s=39;const next=()=>s=(Math.imul(s,1664525)+1013904223)>>>0;
 for(const a of edge)for(const b of edge)out.push(invoke(a,b)>>>0);
 for(let i=0;i<4096;i++)out.push(invoke(next(),next())>>>0);
 const observed=Buffer.from(out.join("\n")+"\n","ascii");
 assert(observed.equals(fs.readFileSync(path.join(dir,"expected.txt"))));
 fs.writeFileSync(path.join(dir,"observed.txt"),observed,{flag:"wx"});
}
run().catch(e=>{console.error(e);process.exitCode=1;});
