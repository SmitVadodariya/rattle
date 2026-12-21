'use strict';
const {readFileSync} = require('node:fs');
const {WASI} = require('node:wasi');
const payload = readFileSync(process.argv[2]);
const module_ = new WebAssembly.Module(payload);
const assert = require('node:assert/strict');
assert.deepEqual(WebAssembly.Module.imports(module_), [
  {module:'wasi_snapshot_preview1', name:'proc_exit', kind:'function'},
]);
assert.deepEqual(WebAssembly.Module.exports(module_), [
  {name:'memory', kind:'memory'}, {name:'_start', kind:'function'},
]);
const wasi = new WASI({version: 'preview1', args: [], env: {}, preopens: {}, returnOnExit: true});
const instance = new WebAssembly.Instance(module_, {wasi_snapshot_preview1: wasi.wasiImport});
const status = wasi.start(instance);
if (new Uint8Array(instance.exports.memory.buffer, 64, 2).some(Boolean)) {
  throw Error("scoped Option scratch retained after the borrower returned");
}
process.exitCode = status;
