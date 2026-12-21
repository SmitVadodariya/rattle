#!/usr/bin/env python3
"""Ordinary by-value return across GCC-lowered Rattle and an independent Clang C TU.
build <stage> | verify <stage> <receipt> [qemu-riscv64]. No syscall shims or expected-output printing by the build.
"""
import hashlib,json,os,platform,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
GCC="riscv64-linux-gnu-gcc"; CLANG="clang"
def need(test,msg):
    if not test: raise RuntimeError(msg)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def run(*cmd, **kw):
    return subprocess.run(list(map(str,cmd)),check=True,**kw)
API="""typedef unsigned char byte;
typedef struct { byte field_0, field_1, field_2, field_3, field_4; } Record;
_Static_assert(sizeof(Record)==5 && _Alignof(Record)==1,"record layout");
_Static_assert(__builtin_offsetof(Record, field_4)==4,"record field order");
extern Record rooted_record_producer(void);
"""
CALLER=API+"""
#include <stdio.h>
int main(void) { Record x=rooted_record_producer();
  const unsigned char out[]={x.field_0,x.field_1,x.field_2,x.field_3,x.field_4};
  return fwrite(out, 1, sizeof(out), stdout)==sizeof(out) ? 0 : 2;
}
"""
ENTRY="""extern unsigned char rattle_lowered_main(void);
int main(void){return rattle_lowered_main();}
"""
SUPPLIERS={"canonical":(0,1,2,9,4),"after_changed":(0,1,2,9,5),
           "second_already_set":(0,1,2,3,4),"between_changed":(0,1,8,9,4)}
CASES={
    "gcc_original_to_clang":(0,bytes((0,1,2,9,4))),
    "gcc_mutant_to_clang":(0,bytes((0,1,2,9,5))),
    "clang_canonical_to_gcc":(0,b""),
    "clang_after_changed_to_gcc":(1,b""),
    "clang_second_already_set_to_gcc":(0,b""),
    "clang_between_changed_to_gcc":(1,b""),
    "all_rattle_original":(0,b""),"all_rattle_mutant":(1,b""),
}
def build(stage):
    stage.mkdir(parents=True,exist_ok=False)
    for name in ("original","mutant"):
        ref=0 if name=="original" else 1
        need((ROOT/"source"/("native-"+name+".status")).read_text().strip()==str(ref),name)
        need((ROOT/"source"/("interpreter-"+name+"-result.txt")).read_text().strip()=="returned "+str(ref),name)
    originals=json.loads((ROOT/"source-sha256.json").read_text())
    for name,digest in originals.items():need(sha(ROOT/"source"/name)==digest,name)
    (stage/"caller.c").write_text(CALLER);(stage/"entry.c").write_text(ENTRY)
    for name,v in SUPPLIERS.items():
        (stage/(name+".c")).write_text(API+"Record rooted_record_producer(void){return (Record){"+",".join(map(str,v))+"};}\n")
    flags=["-march=rv64gc","-mabi=lp64d","-O2","-fno-lto","-fno-pie","-std=c11"]
    def obj(cc,src,name):
        extra=["--target=riscv64-linux-gnu","--gcc-toolchain=/usr"] if cc==CLANG else []
        run(cc,*extra,*flags,"-c",src,"-o",stage/(name+".o"))
    for name in ["original-app","original-producer","mutant-producer"]:
        obj(GCC,ROOT/"source"/(name+".c"),name)
    for name in ["caller","entry",*SUPPLIERS]:obj(CLANG,stage/(name+".c"),name)
    for name in CASES:
        if name.startswith("gcc_"): objs=[name.split("_")[1]+"-producer","caller"]
        elif name.startswith("clang_"):objs=["original-app",name[6:-7],"entry"]
        else:objs=["original-app",name.split("_")[-1]+"-producer","entry"]
        run(GCC,*flags,"-static","-no-pie","-Wl,--build-id=none",*(stage/(o+".o") for o in objs),"-o",stage/(name+".elf"))
    # Callers and producers really are distinct object files: inspect the pre-link symbol tables.
    syms={}
    for name in ("caller","original-app","original-producer","mutant-producer",*SUPPLIERS):
        out=run("riscv64-linux-gnu-nm",stage/(name+".o"),capture_output=True,text=True).stdout
        kind="U" if name in ("caller","original-app") else "T"
        need(any(line.split()[-2:]==[kind,"rooted_record_producer"] for line in out.splitlines()),name)
        syms[name]=out
    (stage/"symbols.json").write_text(json.dumps(syms,indent=2,sort_keys=True)+"\n")
    (stage/"compilers.txt").write_text("\n".join(run(cc,"--version",capture_output=True,text=True).stdout.splitlines()[0] for cc in (GCC,CLANG))+"\n")
def verify(stage,receipt,emu=None):
    results={}
    for name,(want,expected) in CASES.items():
        f=stage/(name+".elf");b=f.read_bytes()
        need(b[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",b,16)==(2,243) and (struct.unpack_from("<I",b,48)[0]&6)==4,"not RV64 static LP64D executable")
        po=struct.unpack_from("<Q",b,32)[0];size,count=struct.unpack_from("<HH",b,54)
        need(not any(struct.unpack_from("<I",b,po+i*size)[0] in (2,3) for i in range(count)),"dynamic ELF")
        f.chmod(0o500)
        p=subprocess.run(([emu] if emu else [])+[str(f.resolve())],input=b"",capture_output=True,timeout=15)
        need((p.returncode,p.stdout,p.stderr)==(want,expected,b""),(name,p.returncode,p.stdout.hex(),p.stderr))
        results[name]={"exit":p.returncode,"five_field_bytes_hex":p.stdout.hex(),"sha256":sha(f)}
    receipt.write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    if sys.argv[1]=="build":build(Path(sys.argv[2]))
    elif sys.argv[1]=="verify":verify(Path(sys.argv[2]),Path(sys.argv[3]),*sys.argv[4:])
    else:raise SystemExit("use build or verify")
