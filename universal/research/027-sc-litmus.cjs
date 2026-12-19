'use strict';
const assert=require('node:assert/strict');
const threads=[[['w','x',1],['r','y',0]],[['w','y',1],['r','x',1]]];
const outcomes={};
function walk(pc,mem,regs){
 if(pc.every(x=>x===2)){const k=regs.join(',');outcomes[k]=(outcomes[k]||0)+1;return;}
 for(let t=0;t<2;t++)if(pc[t]<2){
 const p=pc.slice(),m={...mem},r=regs.slice();
 const [op,key,v]=threads[t][p[t]++];
 if(op==='w')m[key]=v;else r[v]=m[key];
 walk(p,m,r);
 }
}
walk([0,0],{x:0,y:0},[]);
assert.deepEqual(outcomes,{'0,1':1,'1,0':1,'1,1':4});
console.log({schedules:6,outcomes,scope:'sequential consistency only'});
