"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs");
const b=fs.readFileSync(process.argv[2]);
let p=8,ncode=0;
const leb=()=>{let value=0,shift=0,a;do{assert(p<b.length&&shift<35);a=b[p++];value+=(a&127)*2**shift;shift+=7;}while(a&128);return value;};
while(p<b.length){
  const id=b[p++],len=leb(),end=p+len;assert(end<=b.length);
  if(id!==10){p=end;continue;}
  ncode++;
  assert.equal(leb(),6);
  for(let i=0;i<6;i++){
    const body=leb(),stop=p+body;assert.equal(leb(),0);
    assert.equal(b[p++],0x41);assert(leb()<=32);
    assert.equal(b[p++],0x0b);assert.equal(p,stop);
  }
  assert.equal(p,end);
}
assert.equal(ncode,1);
(async()=>{
 const module=await WebAssembly.compile(b);
 assert.deepEqual(WebAssembly.Module.imports(module),[]);
 assert.deepEqual(WebAssembly.Module.exports(module).filter(x=>x.kind==="function").map(x=>x.name).sort(),
 ["array7","array7_align","pointer","pointer_align","usize","usize_align"]);
 const r=(await WebAssembly.instantiate(module)).exports;
 console.log(JSON.stringify({usize:[r.usize(),r.usize_align()],NonNull:[r.pointer(),r.pointer_align()],"[u32;7]":[r.array7(),r.array7_align()]}));
})().catch(e=>{console.error(e);process.exitCode=1;});
