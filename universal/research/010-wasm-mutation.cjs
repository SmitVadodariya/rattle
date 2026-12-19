// Reproduce report 010 using the original deterministic corpus.
const fs=require('node:fs'),path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'009-wasm-differential.cjs'),'utf8').split('for(let p=0;')[0];
eval(source+`
let boundaryDetected=0,prefixDetected=0,randomDetected=0,extra=0;
const edges=[0,1,2,31,32,63,64,127,255,65535,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];
for(let p=0;p<1000;p++){
 const code=[32,rand()%2];for(let j=0,n=1+rand()%40;j<n;j++)code.push(32,rand()%2,keys[rand()%keys.length]);
 const f=compile(code), mutant=code.slice();mutant[4]=keys[(keys.indexOf(mutant[4])+1)%keys.length];const g=compile(mutant);
 let found=false;for(let k=0;k<64;k++){const a=rand(),b=rand(),e=interpret(code,[a,b]);assert.equal(BigInt(f(a,b)>>>0),e);if(BigInt(g(a,b)>>>0)!==e)found=true;tests++;}if(found)randomDetected++;
 const pf=compile(code.slice(0,5)),pg=compile(mutant.slice(0,5));let prefix=false;
 for(const a of edges)for(const b of edges){const e=interpret(code,[a,b]);assert.equal(BigInt(f(a,b)>>>0),e);if(BigInt(g(a,b)>>>0)!==e)found=true;const pe=interpret(code.slice(0,5),[a,b]);assert.equal(BigInt(pf(a,b)>>>0),pe);if(BigInt(pg(a,b)>>>0)!==pe)prefix=true;extra+=2;}
 if(found)boundaryDetected++;if(prefix||found)prefixDetected++;
}
console.log({tests,extra,randomDetected,boundaryDetected,prefixDetected});
`);