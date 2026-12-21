import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {WASI} from 'node:wasi';
import {join} from 'node:path';
const [wasmPath,nativePath,dir]=process.argv.slice(2);
const sha=(p)=>createHash('sha256').update(p).digest('hex');
const native=fs.readFileSync(nativePath);
assert.equal(sha(native),'9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da');
const wb=fs.readFileSync(wasmPath),mod=new WebAssembly.Module(wb);
assert.deepEqual(WebAssembly.Module.imports(mod),[{module:'wasi_snapshot_preview1',name:'fd_write',kind:'function'}]);
const path=join(dir,'batch-stdout.txt'),fd=fs.openSync(path,'wx');
let cases=0, emitted=0, controls=0;
try {
 const wasi=new WASI({version:'preview1',args:[],env:{},preopens:{},stdout:fd,stderr:fd,returnOnExit:true});
 const inst=new WebAssembly.Instance(mod,wasi.getImportObject());
 wasi.initialize(inst);
 const {memory,actual_plain_printer_batch:batch,packed_plain:plain,original_decimal_spell:digits,
        write_directly_from_original_mir:write}=inst.exports;
 const ram=new Uint8Array(memory.buffer);
 for(const depth of [0,1,32])for(const plus of [0,1])for(const alt of [0,1])
 for(const width of [0,1,2,0xffffffff])for(const prec of [0,1,63])for(const dbg of [0,1])for(const placing of [0,1,2,3,4,5,6,7]){
  const expect=+(!depth&&!plus&&!alt&&!width&&!prec&&!dbg);
  assert.equal(plain(depth,plus,alt,width,prec,dbg,placing),expect);
  cases++;
 }
 const buffer=196864,text=197120,tail=197376;
 ram.set(Buffer.from('12345678'),text);
 ram.set(Buffer.from('\n'),tail);
 for (const [a,aLen,b,bLen,start,expected] of [
  [text,8,tail,1,0,'12345678\n'],[text,8,tail,1,119,'12345678\n'],
  [text,8,tail,0,120,'12345678'],[text,0,tail,1,127,'\n'],[text,0,tail,0,128,''],
 ]){
  ram.fill(0x9f,buffer-1,buffer+129);
  assert.equal(batch(buffer,a,aLen,b,bLen,start),start+aLen+bLen);
  assert.equal(Buffer.from(ram.slice(buffer+start,buffer+start+aLen+bLen)).toString(),expected);
  assert.ok(ram.slice(buffer,buffer+start).every(v=>v===0));
  assert.ok(ram.slice(buffer+start+aLen+bLen,buffer+128).every(v=>v===0));
  assert.equal(ram[buffer-1],0x9f);assert.equal(ram[buffer+128],0x9f);
 }
 ram[text+20]=255;
 for(const f of [
  ()=>batch(buffer,text,8,tail,1,120),
  ()=>batch(buffer,text,8,tail,0,121),
  ()=>batch(buffer,text,1,tail,1,129),
  ()=>batch(buffer,buffer,1,tail,1,0),
  ()=>batch(buffer,text+20,1,tail,0,0),
  ()=>batch(buffer,262143,2,tail,1,0),
  ()=>plain(0,2,0,0,0,0,0),
  ()=>plain(0,0,0,0,0,0,8),
 ]){
  assert.throws(f,WebAssembly.RuntimeError);controls++;
 }
 const U=(v)=>BigInt.asUintN(32,v), scalar=(a,b)=>U(U(a+b)*b);
 const EDGE=[0n,1n,2n,2147483647n,2147483648n,4294967294n,4294967295n];
 function value(n){
  const start=digits(text,48,n);
  const len=batch(buffer,text+start,48-start,tail,1,0);
  assert.equal(write(1,buffer,len),0n);
  emitted++;
 }
 for(const a of EDGE)for(const b of EDGE)value(scalar(a,b));
 let seed=39n;
 const step=()=>{seed=U(seed*1664525n+1013904223n);return seed;};
 for(let i=0;i<65536;i++)value(scalar(step(),step()));
}finally{fs.closeSync(fd);}
const bytes=fs.readFileSync(path);
assert.deepEqual(bytes,native);
const m={arch:process.arch,wasm_sha256:sha(wb),actual_num_calls:emitted,observed_stdout_bytes:bytes.length,
 stdout_sha256:sha(bytes),packed_option_cases:cases,capacity_success_cases:5,trapped_unsupported_or_invalid:controls,
 scope:'real standard library plain nonnegative Formatter/Printer fitting branch compiled from typed MIR; harness still owns input loop/literal/flush, not full unchanged 040'};
fs.writeFileSync(join(dir,'k16.json'),JSON.stringify(m,null,2)+'\n');
console.log(JSON.stringify(m));
