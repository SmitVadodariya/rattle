'use strict';
const assert=require('node:assert/strict');
// Independent bounded tail coverage model, not an ISA or compiler proof.
function cover(n,vl,mutant=false){
 const hits=Array(n).fill(0);let p=0;
 while(p<n){const active=Math.min(vl,n-p);
 for(let j=0;j<(mutant?vl:active);j++){if(p+j>=n)return false;hits[p+j]++;}
 p+=active;
 }
 return hits.every(x=>x===1);
}
let cases=0,negative=0;
for(let n=0;n<=1024;n++)for(let vl=1;vl<=64;vl++){
 assert(cover(n,vl));cases++;
 if(n%vl){assert(!cover(n,vl,true));negative++;}
}
console.log({cases,negative});
