'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const edge=[0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];
const expected=[];function add(a,b){expected.push(String(BigInt.asUintN(32,(BigInt(a)+BigInt(b))*BigInt(b))));}
for(const a of edge)for(const b of edge)add(a,b);
let seed=39;function next(){return seed=(Math.imul(seed,1664525)+1013904223)>>>0;}
for(let i=0;i<65536;i++)add(next(),next());
function verify(s){const rows=s.trimEnd().split(/\r?\n/);assert.equal(rows.length,expected.length);for(let i=0;i<rows.length;i++)assert.equal(rows[i],expected[i],'row '+i);}
const good=expected.join('\n')+'\n';verify(good);
for(const bad of [good.replace(/^0\n/,'1\n'),good.slice(0,good.lastIndexOf('\n',good.length-2)+1),'9\n'+good])assert.throws(()=>verify(bad));
if(process.argv[2]){verify(fs.readFileSync(process.argv[2],'utf8'));console.log('External output matched');}
else console.log('Comparator self-test only; no Rattle execution');
