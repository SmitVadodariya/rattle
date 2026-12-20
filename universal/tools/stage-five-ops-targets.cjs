"use strict";
const {compile}=require("./stage-five-wasm.cjs");
const fs=require("node:fs");
const path=require("node:path");
const assert=require("node:assert/strict");
const names=["add","sub","mul","and","copy","constant","mixed"];
async function emit(raw, dest) {
 const bytes=compile(raw);
 const mod=await WebAssembly.compile(bytes);
 assert.deepEqual(WebAssembly.Module.imports(mod),[]);
 assert.deepEqual(WebAssembly.Module.exports(mod),[{name:"scalar",kind:"function"}]);
 if(dest)fs.writeFileSync(dest,bytes,{flag:"wx"});
 return (await WebAssembly.instantiate(mod)).exports.scalar;
}
async function main(){
 const dir=process.argv[2];
 assert(dir);
 const reads=n=>fs.readFileSync(path.join(dir,n+".tsv"),"utf8");
 const fsx=await Promise.all(names.map(n=>emit(reads(n),path.join(dir,n+".wasm"))));
 const edges=[0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff];
 let state=39;
 const step=()=>state=(Math.imul(state,1664525)+1013904223)>>>0;
 const out=[];
 const observe=(a,b)=>out.push(fsx.map(f=>f(a,b)>>>0).join(",")+"\n");
 for(const a of edges)for(const b of edges)observe(a,b);
 for(let i=0;i<4096;i++)observe(step(),step());
 assert.equal(out.length,4265);
 const observed=Buffer.from(out.join(""),"ascii");
 fs.writeFileSync(path.join(dir,"observed.csv"),observed,{flag:"wx"});
 assert(observed.equals(fs.readFileSync(path.join(dir,"expected.csv"))));
 const add=reads("add");
 const mutation=add.replace(/(^|\n)add\t/,"$1sub\t");
 assert.notEqual(add,mutation);
 const mutated=await emit(mutation,path.join(dir,"mutated-add.wasm"));
 assert.equal(fsx[0](0xffffffff,2)>>>0,1);
 assert.equal(mutated(0xffffffff,2)>>>0,0xfffffffd);
 const unsupported=add.replace(/(^|\n)add\t/,"$1call\t");
 assert.throws(()=>compile(unsupported));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
