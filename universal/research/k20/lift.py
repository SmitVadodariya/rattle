"""Lift *only* the exact accepted K10 and L2 Wasm bodies into LLVM assembly.
No iterator or arithmetic algorithm is restated. Calls become linker relocations.
K10's module-private absolute scratch offsets relocate to one data symbol.
"""
import base64
import hashlib
from pathlib import Path
import re
import sys


K10 = "80d915928ff5053d7df7d79896ffad4a0228aa3b04cef92e35c4ce1e42b62f23"
L2 = "43da0eaa0578aba2e361b23f2c15af719b4ecca16f7b722394152fedd8bdd7c7"
K19 = "87f7c9e2344aa4d4953f98c16f709104e2a1caa76b08cc7369dd1383f68a6e69"
SCRATCH = {
    0: {64, 160}, 1: {128, 132}, 9: {320}, 10: {64, 384, 388, 392},
}
SIMPLE = {
    0x00: "unreachable", 0x0f: "return", 0x45: "i32.eqz", 0x46: "i32.eq",
    0x4b: "i32.gt_u", 0x4f: "i32.ge_u", 0x6a: "i32.add", 0x6c: "i32.mul",
}
INDEX = {0x0c: "br", 0x20: "local.get", 0x21: "local.set"}


def need(value, why):
    if not value:
        raise ValueError(why)


def checked(raw, digest):
    need(hashlib.sha256(raw).hexdigest() == digest, "not the exact accepted input")
    return raw


class Read:
    def __init__(self, raw):
        self.raw = raw
        self.i = 0

    def take(self, n=1):
        need(self.i + n <= len(self.raw), "truncated Wasm")
        result = self.raw[self.i:self.i+n]
        self.i += n
        return result

    def u8(self):
        return self.take()[0]

    def integer(self, signed=False):
        value = 0
        for shift in range(0, 35, 7):
            b = self.u8()
            value |= (b & 127) << shift
            if b < 128:
                if signed and b & 64:
                    value -= 1 << (shift+7)
                need(-(1<<31) <= value < (1<<31) if signed else value < (1<<32),
                     "out-of-range i32 immediate")
                return value
        raise ValueError("overlong Wasm immediate")

    def vector(self, f):
        return [f() for _ in range(self.integer())]

    def done(self):
        return self.i == len(self.raw)


def sections(raw):
    inp = Read(raw)
    need(inp.take(8) == b"\0asm\x01\0\0\0", "wrong Wasm header")
    data = {}
    while not inp.done():
        key = inp.u8()
        need(key not in data, "duplicate section")
        data[key] = inp.take(inp.integer())
    return data


def assembly(raw, names, publics, iterator):
    secs = sections(raw)
    need(list(secs)==([1,3,5,7,10] if iterator else [1,3,7,10]), "unexpected sections")
    if iterator:
        need(secs[5]==b"\x01\x01\x01\x01", "unexpected isolated K10 memory")
    ty = Read(secs[1])
    def type_():
        need(ty.u8() == 0x60, "unexpected type")
        pins, ret = ty.vector(ty.u8), ty.vector(ty.u8)
        need(all(v == 0x7f for v in pins) and ret == [0x7f], "unexpected value ABI")
        return len(pins)
    types = ty.vector(type_)
    need(ty.done(), "trailing types")
    fs = Read(secs[3])
    params = [types[v] for v in fs.vector(fs.integer)]
    need(fs.done() and len(params) == len(names), "unexpected function inventory")
    exp = Read(secs[7])
    exports = dict(exp.vector(lambda:(exp.take(exp.integer()).decode(),(exp.u8(),exp.integer()))))
    need(exp.done() and exports == ({"init":(0,10),"next":(0,1),"drop":(0,8),"memory":(2,0)}
                                    if iterator else {"scalar":(0,2)}), "unexpected K10/L2 export names")
    fn = Read(secs[10])
    bodies = fn.vector(lambda: Read(fn.take(fn.integer())))
    need(len(bodies) == len(names) and fn.done(), "unexpected body inventory")
    out = []
    for n, (q, name, args) in enumerate(zip(bodies,names,params)):
        sig = "(" + ", ".join(["i32"]*args) + ") -> (i32)"
        localgroups = q.vector(lambda: (q.integer(),q.u8()))
        need(all(localty == 0x7f for _,localty in localgroups), "wrong local type")
        locs = sum(x for x,_ in localgroups)
        out += [f'.section .text.{name},"",@', f'.type {name},@function']
        if n in publics:
            out += [f'.globl {name}', f'.hidden {name}']
        out += [f'{name}:',f'  .functype {name} {sig}']
        if locs:
            out += ['  .local '+", ".join(["i32"]*locs)]
        stack = []
        found = set()
        ended = False
        while not q.done():
            op = q.u8()
            if op in SIMPLE:
                asm = SIMPLE[op]
            elif op in INDEX:
                num = q.integer()
                need(num < (len(stack) if op == 0x0c else args+locs), "invalid local/branch")
                asm = f"{INDEX[op]} {num}"
            elif op == 0x10:
                dst = q.integer()
                need(dst < len(names), "call escaped closed module")
                asm = "call " + names[dst]
            elif op in (0x28,0x36):
                need(iterator and q.integer() == 2 and q.integer() == 0, "unexpected load/store")
                asm = ("i32.load" if op == 0x28 else "i32.store") + " 0"
            elif op == 0x41:
                val = q.integer(True)
                if val >= 64:
                    need(iterator and val in SCRATCH.get(n,set()), "unrecognized address")
                    found.add(val)
                    asm = f"i32.const k20_workspace+{val}"
                else:
                    asm = f'i32.const {val}'
            elif op in (0x02,0x04):
                need(q.u8()==0x40,"unexpected non-void block")
                stack.append("block" if op == 0x02 else "if")
                asm = "block void" if op == 0x02 else "if"
            elif op == 0x05:
                need(stack and stack[-1] == "if","unexpected else")
                asm = "else"
            elif op == 0x0b:
                if stack:
                    asm = "end_" + stack.pop()
                else:
                    need(q.done(),"trailing body bytes")
                    asm = "end_function"
                    ended = True
            elif op == 0xfc:
                need(iterator and (q.integer(),q.integer(),q.integer())==(10,0,0),"foreign memory")
                asm = "memory.copy 0, 0"
            else:
                raise ValueError(f"unsupported opcode {op:#x}")
            out.append("  " + asm)
        need(ended and not stack and found == (SCRATCH.get(n,set()) if iterator else set()), "address/control inventory mismatch")
    return out


def output(src, out):
    it=checked(base64.b64decode((src/'iterator.k10.wasm.base64').read_text()),K10)
    scalar=checked(base64.b64decode((src/'scalar.l2.wasm.base64').read_text()),L2)
    main=checked((src/'generated-main.c').read_bytes(),K19).decode()
    names=["k20_take","k20_next","k20_u32_no_drop","k20_slot_no_drop","k20_resolve_drop",
           "k20_clear","k20_drop_array","k20_drop_window","k20_drop_iter","k20_from_array","k20_init"]
    code = assembly(it,names,{1,8,10},True)
    code += assembly(scalar,["k20_scalar_add","k20_scalar_mul","core_scalar"],{2},False)
    code += ['.section .bss.k20_workspace,"",@','.globl k20_workspace','.hidden k20_workspace',
             '.type k20_workspace,@object','.p2align 4','k20_workspace:','  .zero 512',
             '.size k20_workspace, 512']
    # Do not change any of K19's authenticated main, formatting or lifecycle bodies.
    main,n=re.subn(r'^__attribute__\(\(import_module\("rattle_verified_core"\), import_name\("(?:into_iter|next|drop|scalar)"\)\)\)\n','',main,flags=re.M)
    need(n == 4, "unexpected Core binding inventory")
    main,n=re.subn(r'^__attribute__\(\(export_name\("[^"]+"\)\)\)\n', '', main, flags=re.M)
    need(n == 12,"unexpected archived probe exports")
    need(main.count('u32 actual_rattle_040_main(void)')==1 and main.count('u32 source_mutant_040_main(void)')==1,"entry symbols changed")
    out.mkdir(parents=True,exist_ok=True)
    (out/'verified-core.s').write_text("\n".join(code)+"\n")
    (out/'linked-main.c').write_text(main)


if __name__ == '__main__':
    output(Path(sys.argv[1]),Path(sys.argv[2]))
