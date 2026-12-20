"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const dir=process.argv[2];
async function load(f){
 const binary=await WebAssembly.compile(fs.readFileSync(path.join(dir,f)));
 assert.deepEqual(WebAssembly.Module.imports(binary),[]);
 assert.deepEqual(WebAssembly.Module.exports(binary),[{name:"choose",kind:"function"}]);
 return (await WebAssembly.instantiate(binary)).exports.choose;
}
async function run(){
 const choose=await load("choose.wasm"),swap=await load("swap.wasm");
 const edge=[0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff];
 let seed=39;const next=()=>seed=(Math.imul(seed,1664525)+1013904223)>>>0;
 const out=[];
 for(const a of edge)for(const b of edge)out.push(choose(a,b)>>>0);
 for(let i=0;i<4096;i++){const a=next(),b=next();out.push(choose(a,i%2===0?a:b)>>>0);}
 const data=Buffer.from(out.join("\n")+"\n","ascii");
 fs.writeFileSync(path.join(dir,"observed.txt"),data,{flag:"wx"});
 assert(data.equals(fs.readFileSync(path.join(dir,"expected.txt"))));
 assert.equal(choose(0,0)>>>0,2779096485);assert.equal(swap(0,0)>>>0,2147483649);
 assert.equal(choose(0,1)>>>0,2147483649);assert.equal(swap(0,1)>>>0,2779096485);
}
run().catch(e=>{console.error(e);process.exitCode=1;});
