'use strict';
const assert=require('node:assert/strict');
// Two FIFO store buffers, one store then one load per thread.
// This is a bounded TSO-style abstraction, not a complete x86 model.
function read(s,t,a) {
 const own=s.buf[t].findLast(b=>b[0]===a);
 return own ? own[1] : s.mem[a];
}
function explore(fence){
 const out=new Set(),seen=new Set();
 function visit(s){
  const k=JSON.stringify(s);if(seen.has(k))return;seen.add(k);
  if(s.pc.every(p=>p===2)&&s.buf.every(b=>!b.length)){out.add(s.r.join(','));return;}
  for(let t=0;t<2;t++){
   if(s.buf[t].length){const n=structuredClone(s);const [a,v]=n.buf[t].shift();n.mem[a]=v;visit(n);}
   if(s.pc[t]===0){const n=structuredClone(s);n.buf[t].push([t,1]);n.pc[t]++;visit(n);}
   if(s.pc[t]===1&&(!fence||!s.buf[t].length)){const n=structuredClone(s);const a=1-t;n.r[t]=read(n,t,a);n.pc[t]++;visit(n);}
  }
 }
 visit({pc:[0,0],buf:[[],[]],mem:[0,0],r:[null,null]});
 return [...out].sort();
}
assert.deepEqual(explore(false),['0,0','0,1','1,0','1,1']);
assert.deepEqual(explore(true),['0,1','1,0','1,1']);
console.log({unfenced:explore(false),fenced:explore(true)});

// Two pending writes to x separated by a write to y. Verify the youngest
// matching value locally and only drained values on the other thread.
const state={mem:[0,0],buf:[[[0,1],[1,7],[0,2]],[]]};
const visibility=[];
for (;;) {
 visibility.push([read(state,0,0),read(state,0,1),read(state,1,0),read(state,1,1)]);
 if (!state.buf[0].length) break;
 const [address,value]=state.buf[0].shift();
 state.mem[address]=value;
}
assert.deepEqual(visibility,[[2,7,0,0],[2,7,1,0],[2,7,1,7],[2,7,2,7]]);
console.log({visibility});
