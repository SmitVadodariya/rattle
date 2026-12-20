"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const dir=process.argv[2];
async function run(){
 const bytes=fs.readFileSync(path.join(dir,"scalar.wasm"));
 const code=Buffer.from([0x20,0,0x20,1,0x10,0,0x20,1,0x10,1,0x0b]);
 assert(bytes.includes(code),"no direct call instruction in emitted caller");
 const bin=await WebAssembly.compile(bytes);
 assert.deepEqual(WebAssembly.Module.imports(bin),[]);
 assert.deepEqual(WebAssembly.Module.exports(bin),[{name:"scalar",kind:"function"}]);
 const {scalar}=await WebAssembly.instantiate(bin).then(x=>x.exports);
 assert.equal(scalar(0xffffffff,2)>>>0,2);
 const edge=[0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff],out=[];
 let s=39;const next=()=>s=(Math.imul(s,1664525)+1013904223)>>>0;
 for(const a of edge)for(const b of edge)out.push(scalar(a,b)>>>0);
 for(let i=0;i<65536;i++)out.push(scalar(next(),next())>>>0);
 const observed=Buffer.from(out.join("\n")+"\n","ascii");
 assert(observed.equals(fs.readFileSync(path.join(dir,"expected.txt"))));
 fs.writeFileSync(path.join(dir,"observed.txt"),observed,{flag:"wx"});
}
run().catch(e=>{console.error(e);process.exitCode=1;});
