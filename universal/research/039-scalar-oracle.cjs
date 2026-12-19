'use strict';
const assert=require('node:assert/strict');
// Independent scalar oracle for the 036 expression; not Rattle compiler output.
const mask=0xffffffffn;
function reference(a,b){return Number(((BigInt(a)+BigInt(b))*BigInt(b))&mask);}
function split(a,b){return (Math.imul(a,b)+Math.imul(b,b))>>>0;}
const edge=[0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];
let seed=39;function next(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed;}
let count=0,mutants=0;
function check(a,b){const r=reference(a,b);assert.equal(split(a,b),r);assert.equal(Math.imul((a+b)>>>0,b)>>>0,r);if((Math.imul(a,b)>>>0)!==r)mutants++;count++;}
for(const a of edge)for(const b of edge)check(a,b);
for(let i=0;i<65536;i++)check(next(),next());
assert(mutants>0);
console.log(JSON.stringify({count,mutants,scope:'scalar modular arithmetic oracle'}));
