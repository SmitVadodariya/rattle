'use strict';
const assert=require('node:assert/strict');
// Exhaustive reduced-width congruence check, not an AnTT proof.
let cases=0,negative=0;
for(let w=1;w<=8;w++){
 const m=2**w;
 for(let a=0;a<m;a++)for(let b=0;b<m;b++){
 const r=((a+b)*b)%m;
 assert.equal((((a+b)%m)*b)%m,r);
 assert.equal((a*b+b*b)%m,r);
 if((a*b)%m!==r)negative++;
 cases++;
 }
}
assert(negative>0);
console.log(JSON.stringify({cases,negative}));
