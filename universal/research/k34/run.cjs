'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
(async()=>{
 const bytes=fs.readFileSync(process.argv[2]);assert(WebAssembly.validate(bytes));
 const m=new WebAssembly.Module(bytes);assert.deepEqual(WebAssembly.Module.imports(m),[]);
 assert.deepEqual(WebAssembly.Module.exports(m),[{name:'lent',kind:'function'}]);
 const {lent}=new WebAssembly.Instance(m).exports;
 const rows=[];
 for(let i=0;i<=256;i++){const v=lent(i);assert.equal(v,2);rows.push([i,v]);}
 // Repeat in reverse, including None after every payload, to catch lingering state.
 for(let i=256;i>=0;i--){assert.equal(lent(i),2);assert.equal(lent(0),2);}
 for(const invalid of [-1,257,65536])assert.throws(()=>lent(invalid),WebAssembly.RuntimeError);
 fs.writeFileSync(process.argv[3],JSON.stringify(rows)+'\n');
 console.log('PASS: 257 valid inputs, 514 reverse/interleaved calls, three invalid external inputs, one exported function, no imports.');
})().catch(e=>{console.error(e);process.exitCode=1});
