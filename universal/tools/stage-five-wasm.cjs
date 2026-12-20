"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");

function leb(n, signed = false) {
  assert(Number.isInteger(n));
  let b = BigInt(n), out=[];
  for (;;) {
    const nibble = Number(b & 127n);
    b >>= 7n;
    const done = signed ? (b===0n && !(nibble&64)) || (b===-1n && (nibble&64)) : b===0n;
    out.push(nibble | (done ? 0 : 128));
    if (done) return out;
    assert(out.length < 6 && (signed || b>=0n), "bad LEB");
  }
}
function vector(payload) { return [...leb(payload.length), ...payload]; }
function section(id, payload) { return [id, ...vector(payload)]; }
function compile(tsv) {
  assert(tsv.length>0 && tsv.length<=8192 && tsv.endsWith("\n") && /^[\x09\x0a\x20-\x7e]+$/.test(tsv));
  const rows=tsv.slice(0,-1).split("\n").map(s=>s.split("\t"));
  const [header,...ops]=rows, u32=/^(0|[1-9][0-9]{0,9})$/;
  assert(header.length===3 && header[0]==="rattle-wasm-i32-v1" && header[1]==="2" && u32.test(header[2]));
  const n=Number(header[2]);
  assert(n<=64 && ops.length>0 && ops.length<=64);
  // The upstream MIR numbers parameters first and then variables.
  const initialized=new Set([0,1]), code=n ? [1,...leb(n),0x7f] : [0];
  const id=v=>{assert(u32.test(v));const i=Number(v);assert(i<n+2);return i;};
  const operand=v=>{
    assert(/^[lc]/.test(v));
    if(v[0]==="l"){const i=id(v.slice(1));assert(initialized.has(i),"uninitialized local");return [0x20,...leb(i)];}
    const k=v.slice(1);assert(u32.test(k));const j=Number(k);assert(j<=0xffffffff);return [0x41,...leb(j|0,true)];
  };
  for(let row=0;row<ops.length;row++){
    const [op,...a]=ops[row];
    if(op==="return"){assert(row===ops.length-1 && a.length===1);code.push(...operand(a[0]));continue;}
    assert(row<ops.length-1,"missing return");
    const d=id(a[0]);assert(d>=2,"assignment to parameter not in tiny subset");
    if(op==="copy"){assert(a.length===2);code.push(...operand(a[1]));}
    else {assert(a.length===3 && (op==="add" || op==="sub" || op==="mul" || op==="xor" || op==="and"));code.push(...operand(a[1]),...operand(a[2]),{add:0x6a,sub:0x6b,mul:0x6c,and:0x71,xor:0x73}[op]);}
    code.push(0x21,...leb(d)); initialized.add(d);
  }
  assert(ops.at(-1)[0]==="return");
  code.push(0x0b);
  return Uint8Array.from([0,97,115,109,1,0,0,0,
    ...section(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),
    ...section(3,[1,0]),
    ...section(7,[1,6,115,99,97,108,97,114,0,0]),
    ...section(10,[1,...vector(code)])]);
}
async function main() {
  const [input,expected,wasm,actual]=process.argv.slice(2);
  const module=await WebAssembly.compile(compile(fs.readFileSync(input,"utf8")));
  assert.deepEqual(WebAssembly.Module.imports(module),[]);
  assert.deepEqual(WebAssembly.Module.exports(module),[{name:"scalar",kind:"function"}]);
  const bytes=compile(fs.readFileSync(input,"utf8"));fs.writeFileSync(wasm,bytes,{flag:"wx"});
  const fn=(await WebAssembly.instantiate(module)).exports.scalar;
  const edge=[0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];
  let seed=39;
  const next=()=>seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  const observed=[];
  for(const a of edge)for(const b of edge)observed.push(String(fn(a,b)>>>0));
  for(let i=0;i<65536;i++)observed.push(String(fn(next(),next())>>>0));
  const text=Buffer.from(observed.join("\n")+"\n","ascii");
  fs.writeFileSync(actual,text,{flag:"wx"});
  assert(text.equals(fs.readFileSync(expected)),"WASM output differs from the actual 040 native bytes");
  // A changed MIR-derived instruction must affect output; do not replace the decoded program with a hard-coded scalar.
  const ir=fs.readFileSync(input,"utf8");
  const changed=ir.replace(/(^|\n)xor\t/,"$1and\t");
  assert.notEqual(changed,ir,"expected decoded bitwise XOR");
  const changedFn=(await WebAssembly.instantiate(compile(changed))).instance.exports.scalar;
  assert.notEqual(changedFn(3,2),fn(3,2));
  for(const bad of [ir+"return\tl0\n",ir.replace("return","jump"),ir.replace(/\tl0/g,"\tl65")])
    assert.throws(()=>compile(bad));
  console.log("WASM actual compare: 65,585 rows matched exact native output; altered/unsupported stream controls passed.");
}
if(require.main===module)main().catch(error=>{console.error(error);process.exitCode=1;});
module.exports={compile};
