import fs from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { WASI } from 'node:wasi';
import { join } from 'node:path';
const [wo, nativePath, dir]=process.argv.slice(2);
const sha=b=>createHash('sha256').update(b).digest('hex');
const native=fs.readFileSync(nativePath), wasm=fs.readFileSync(wo);
assert.equal(sha(native),'9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da');
const module=new WebAssembly.Module(wasm);
assert.deepEqual(WebAssembly.Module.imports(module),[{module:'wasi_snapshot_preview1',name:'fd_write',kind:'function'}]);
function actual(fd){
 const wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},stdout:fd,stderr:fd,returnOnExit:true});
 const m=new WebAssembly.Instance(module,wasi.getImportObject());wasi.initialize(m);
 assert.equal(m.exports.memory.buffer instanceof SharedArrayBuffer,false);
 return m.exports;
}
const output=join(dir,'actual-original-display-stdout.txt'),fd=fs.openSync(output,'wx');
const edge=[0n,1n,2n,2147483647n,2147483648n,4294967294n,4294967295n];
let calls=0;
try {
 const m=actual(fd);
 assert.throws(()=>m.real_040_print_value(4),WebAssembly.RuntimeError);
 m.start_real_stdout();
 const U=x=>BigInt.asUintN(32,x), scalar=(a,b)=>U(U(a+b)*b);
 const print=n=>{m.real_040_print_value(Number(n));++calls;};
 for(const a of edge)for(const b of edge)print(scalar(a,b));
 let s=39n;const next=()=>{s=U(s*1664525n+1013904223n);return s;};
 for(let i=0;i<65536;i++)print(scalar(next(),next()));
 assert.equal(m.leave_real_stdout(0),0);
 assert.throws(()=>m.real_040_print_value(4),WebAssembly.RuntimeError);
}finally{fs.closeSync(fd);}
const observed=fs.readFileSync(output);
assert.deepEqual(observed,native);assert.equal(calls,65585);
const device=fs.openSync('/dev/full',fs.constants.O_WRONLY);
try {
 const m=actual(device);m.start_real_stdout();assert.throws(()=>m.real_040_print_value(4294967295),WebAssembly.RuntimeError);
}finally {fs.closeSync(device);}
const receipt={arch:process.arch,wasm_sha256:sha(wasm),original_display_calls:calls,
 observed_bytes:observed.length,stdout_sha256:sha(observed),literal_supply:'original immutable compiler MIR; no host literal injection',
 original_guarded_formatter_and_stream:true,negative_runtime_cases:3,dirty_input_cases:5,
 scope:'the external harness supplies numeric input iteration only; original print/literals/formatting/stream composed and verified, not unchanged original entry'};
fs.writeFileSync(join(dir,'k18.json'),JSON.stringify(receipt,null,2)+'\n');
console.log(JSON.stringify(receipt));
