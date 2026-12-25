#!/usr/bin/env python3
r"""
Rattle resource probes, source revision 3237c1496bb7566637d2bacf51c67d8c984d4e56.
Run only on a disposable, isolated, no-secret Linux x86-64 workspace. Nothing
is called a compiler proof. All complete inputs remain required.

CAPTURE (run from the pinned rattle/ Bazel package, with the SAME options and
output base used to build only the action's prerequisites; no final build):
  bazel version
  bazel info execution_root
  bazel info output_base
  bazel aquery --define checked=off --include_artifacts --include_commandline \
      --include_param_files --output=jsonproto \
      'mnemonic("Rattle(Contracts|Theorem|Typing|Verdict)",deps(//compiler/cli/verified))' \
      > action-graph.json
  python3 formal_resource_probe.py inventory action-graph.json

MEASURE ONE PROOF ACTION (select exact real action key from inventory;
prebuilt action prerequisites must actually be materialized, not fetched):
  python3 formal_resource_probe.py action action-graph.json ACTION_KEY --checkout /pinned/rattle_repo \
      --output-base /disposable/bazel_out --execroot /disposable/bazel_out/execroot/_main \
      --workers 1 --cap-mib 11000 --seconds 1800 --out /scratch/probe-one
  # repeat with --workers 2, a fresh output directory and the same graph/inputs
Only direct, non-param-file commands from checked=off are supported. Missing
inputs, unexpected environment, unsupported symlinks, etc. stop rather than
guess. Never point this at a shared writable original checkout.

SCOPED EXISTING GENERIC BACKEND THEOREM (not the whole compiler). This is the
same exact named targets and logical limits as run 50477866876, using actual
pinned checker binary and its real complete generic cache, if available:
  python3 formal_resource_probe.py core --checker /pinned/build/antt-core \
      --cache /artifacts/backend-theorem/cache --expect-checker-sha SHA256 \
      --expect-theorem-file-sha SHA256 --expect-cache-tree-sha SHA256 --kernel both --workers 1 \
      --cap-mib 11000 --seconds 900 --out /scratch/scoped-both-one
Repeat --kernel both workers 2 then --kernel new and proved independently.
At the producer, record the complete cache manifest with `python3 formal_resource_probe.py fingerprint-cache CACHE`. The digest must come from the actual authorized producer receipt; never fill it from an unknown cache just to make this pass.
These are cold attempts. `both` already runs sequential kernels. Only compare
measurements with identical source/graph/input manifests; separate passes are
not the exact program-linked final theorem. No network or payment is required.

Preparation evidence: audited original Rattle sources (rules.bzl, checked.bzl,
proofs.bzl, cli arguments, upstream core checker) at PIN and Bazel 9.3.1's
analysis_v2.proto. The attached workspace had no actual checker/cache/action
graph. Syntax and synthetic mechanics-only graph/path checks passed; no
actual worker comparison has run. Do not report a proof or RAM threshold from
the helper tests. The RSS watchdog is sampled, conservative, not a replacement
for the disposable runner's system memory limit. Do not run alongside other
memory-sensitive work; keep the declared copy cap and monitor output disk use.
"""
import argparse, hashlib, json, os, re, shutil, signal, stat
import struct, subprocess, sys, time
from functools import lru_cache
from pathlib import Path, PurePosixPath

PIN = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
STEPS = {"RattleContracts": "contracts", "RattleTheorem": "theorem",
         "RattleTyping": "typing", "RattleVerdict": "verdict"}
MALLOC = {"GLIBC_TUNABLES": "glibc.malloc.top_pad=67108864:glibc.malloc.hugetlb=1:glibc.malloc.tcache_count=1000"}
TARGETS = ("RattleMiniProof.Theorem.pieces_are_compiled",
           "RattleMiniProof.Theorem.pieces_meet_claim")

def need(condition, what):
    if not condition:
        raise RuntimeError(what)

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()

def write_json(path, x):
    path.write_text(json.dumps(x, indent=2, sort_keys=True) + "\n")

def indexed(rows):
    found = {}
    for row in rows:
        k = int(row["id"])
        need(k not in found, "duplicate id in action graph")
        found[k] = row
    return found

def clean_relative(s):
    p = PurePosixPath(s)
    need(bool(str(s)) and not p.is_absolute() and p.parts and
         all(x not in (".", "..") for x in p.parts) and str(p) == s,
         "unsafe or noncanonical exec path")
    return str(p)

class Graph:
    def __init__(self, p):
        self.data = json.loads(p.read_text())
        self.paths = indexed(self.data["pathFragments"])
        self.artifacts = indexed(self.data["artifacts"])
        self.targets = indexed(self.data["targets"])
        self.sets = indexed(self.data.get("depSetOfFiles", []))
    @lru_cache(None)
    def path(self, k):
        row = self.paths[int(k)]
        label = row["label"]
        need("/" not in label and label not in ("", ".", ".."), "invalid path fragment")
        parent = int(row.get("parentId", 0))
        return self.path(parent) + "/" + label if parent else label
    @lru_cache(None)
    def inputs(self, k):
        row = self.sets[int(k)]
        out = set(map(int, row.get("directArtifactIds", [])))
        for s in row.get("transitiveDepSetIds", []): out.update(self.inputs(int(s)))
        return frozenset(out)
    def entry(self, k):
        row = self.artifacts[int(k)]
        return {"path": clean_relative(self.path(int(row["pathFragmentId"]))),
                "tree": bool(row.get("isTreeArtifact", False))}
    def plan(self, action):
        ins = set()
        for s in action.get("inputDepSetIds", []): ins.update(self.inputs(int(s)))
        entries = lambda ids: sorted((self.entry(x) for x in ids), key=lambda e:e["path"])
        return dict(key=action["actionKey"], mnemonic=action["mnemonic"],
            label=self.targets[int(action["targetId"])]["label"],
            argv=action.get("arguments", []),
            environment=action.get("environmentVariables", []),
            execution_info=action.get("executionInfo", []),
            discovers_inputs=bool(action.get("discoversInputs",False)),
            param_files=action.get("paramFiles", []),
            inputs=entries(ins), outputs=entries(action.get("outputIds", [])))
    def chosen(self, key):
        actions = [a for a in self.data["actions"] if a.get("actionKey")==key
                   and a.get("mnemonic") in STEPS]
        need(len(actions)==1, "action key unavailable or ambiguous")
        return self.plan(actions[0])
    def inventory(self):
        return [dict(key=a["actionKey"], mnemonic=a["mnemonic"],
                     label=self.targets[int(a["targetId"])]["label"],
                     outputs=[self.entry(k)["path"] for k in a.get("outputIds",[])])
                for a in self.data["actions"] if a.get("mnemonic") in STEPS]

def authorized_path(path, roots):
    dest=path.resolve(strict=True)
    need(any(dest.is_relative_to(root) for root in roots),
         f"artifact outside explicit authorized pinned roots: {path}")
    need(dest.is_file() or dest.is_dir(), f"special input: {path}")
    return dest

def files_in(root):
    if root.is_dir():
        for folder, dirs, files in os.walk(root):
            for d in dirs:
                need(not (Path(folder)/d).is_symlink(), "nested directory symlink not supported")
            for f in files:
                p = Path(folder)/f
                need(p.is_file() and not p.is_symlink(), "nested special/symlink not supported")
                yield p
    else:
        need(root.is_file() and not root.is_symlink(), "must be regular input")
        yield root

def manifest(root, paths):
    result=[]
    for relative in sorted(paths):
        p=root / clean_relative(relative)
        for f in sorted(files_in(p)):
            result.append((str(f.relative_to(root)), f.stat().st_size,
                           stat.S_IMODE(f.stat().st_mode), sha(f)))
    return sorted(set(result))

def elf_check(binary, static_only):
    with binary.open("rb") as f:
        h = f.read(64)
        need(h[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",h,18)[0]==62,
             "not a little-endian x86-64 ELF")
        phoff=struct.unpack_from("<Q",h,32)[0]
        size,n=struct.unpack_from("<HH",h,54)
        need(size>=56 and n<65535, "unknown ELF header format")
        f.seek(phoff)
        dyn=any(struct.unpack_from("<I",f.read(size))[0]==3 for _ in range(n))
    need(not (static_only and dyn), "dynamic compiler action requires a new audited isolation plan")

def copied(src, target, roots):
    actual=authorized_path(src, roots)
    target.parent.mkdir(parents=True, exist_ok=True)
    if actual.is_dir():
        # Validate nested tree, refuse special or linked members.
        list(files_in(actual))
        shutil.copytree(actual,target,dirs_exist_ok=True)
    else: shutil.copy2(actual,target)

def proc_rss(pid):
    # Conservative sum of RSS for process descendants (shared memory can be counted twice).
    rows={}
    for p in Path("/proc").iterdir():
        if not p.name.isdigit(): continue
        try:
            tail=(p/"stat").read_text().rsplit(")",1)[1].split()
            rows[int(p.name)]=(int(tail[1]), max(0,int(tail[21])))
        except (OSError,ValueError,IndexError): pass
    seen={pid}
    while True:
        more={n for n,(parent,_) in rows.items() if parent in seen}
        if more <= seen: break
        seen.update(more)
    return sum(rows.get(n,(0,0))[1] for n in seen)*os.sysconf("SC_PAGE_SIZE")

def cache_fingerprint(cache):
    need(cache.is_dir() and not cache.is_symlink(),"cache must be a real directory")
    items=manifest(cache.parent,[cache.name])
    # Remove root folder identity so exact cache bytes can move between workers.
    canonical=[(name.split("/",1)[1], size, mode, dig) for name,size,mode,dig in items]
    raw=json.dumps(canonical,sort_keys=True,separators=(",",":")).encode()
    return dict(sha256=hashlib.sha256(raw).hexdigest(),records=canonical)

def require_disk(root, bytes_needed, limit_mib):
    free=shutil.disk_usage(root).free
    need(bytes_needed<=limit_mib*1024*1024,"declared copy exceeds explicit copy cap")
    need(free>=bytes_needed+4*1024**3,"insufficient disk headroom for measurement copies")

def mem_headroom():
    # Linux available RAM and all visible finite cgroup-v2 ancestor limits.
    a = re.search(r"^MemAvailable:\s+(\d+)\s+kB",Path("/proc/meminfo").read_text(),re.M)
    need(a is not None, "cannot read host memory")
    room=int(a.group(1))*1024
    lines=Path("/proc/self/cgroup").read_text().splitlines()
    need(any(line.startswith("0::") for line in lines),
         "only cgroup-v2 runner measurement supported")
    root=Path("/sys/fs/cgroup")
    name=next(line for line in lines if line.startswith("0::"))[3:].lstrip("/")
    path=root/name
    visible=False
    while path.is_relative_to(root):
        mx,cur=path/"memory.max",path/"memory.current"
        if mx.is_file() and cur.is_file():
            visible=True
            maximum=mx.read_text().strip()
            if maximum!="max": room=min(room,max(0,int(maximum)-int(cur.read_text())))
        if path==root: break
        path=path.parent
    need(visible,"cannot inspect cgroup v2 memory controller")
    return room

def run_bounded(argv, out, cap_mib, seconds):
    cap=cap_mib*1024*1024
    need(256<=cap_mib and 1<=seconds<=18000,"invalid bounded run")
    headroom=mem_headroom()
    need(cap<=headroom*4//5,"insufficient measured free-memory headroom for declared cap")
    write_json(out/"command.json", {"argv":argv,"cap_mib":cap_mib,
                                      "seconds":seconds,"available_before_bytes":headroom})
    began=time.monotonic()
    with (out/"stdout.raw").open("wb") as stdout, (out/"stderr.raw").open("wb") as stderr:
        p=subprocess.Popen(argv, stdout=stdout, stderr=stderr, stdin=subprocess.DEVNULL,
                           start_new_session=True, env={"LC_ALL":"C","PATH":"/usr/bin:/bin"})
        peak=0
        why=None
        while True:
            pid,status,usage=os.wait4(p.pid,os.WNOHANG)
            if pid:
                rc=os.waitstatus_to_exitcode(status)
                p.returncode=rc
                break
            peak=max(peak,proc_rss(p.pid))
            if peak>cap: why="RSS_WATCHDOG"
            if time.monotonic()-began>seconds: why="TIMEOUT"
            if why:
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                _,status,usage=os.wait4(p.pid,0)
                rc=os.waitstatus_to_exitcode(status); p.returncode=rc
                break
            time.sleep(0.10)
    result=dict(raw_returncode=rc, watchdog=why, seconds=time.monotonic()-began,
                sampled_family_peak_rss_bytes=peak, wait4_max_rss_kib=usage.ru_maxrss)
    write_json(out/"measurement.json",result)
    return result

def sandbox(work, env, binary, args, dynamic=False):
    need(shutil.which("bwrap") is not None, "bubblewrap unavailable; no fallback outside sandbox")
    argv=["bwrap","--unshare-all","--die-with-parent","--clearenv",
          "--proc","/proc","--dev","/dev","--tmpfs","/tmp","--bind",str(work),"/work",
          "--chdir","/work"]
    if dynamic:
        for p in ("/usr","/lib","/lib64","/etc/ld.so.cache"):
            if Path(p).exists(): argv+=["--ro-bind",p,p]
    for k,v in env.items(): argv+=["--setenv",k,v]
    return argv+["--","/work/"+binary]+args

def action(args):
    checkout=args.checkout.resolve(strict=True)
    outputbase=args.output_base.resolve(strict=True)
    execroot=args.execroot.resolve(strict=True)
    need(execroot.is_relative_to(outputbase) and checkout!=outputbase, "bad isolated checkout/base")
    def git(*words):
        return subprocess.check_output(["git","-C",str(checkout),*words],text=True).strip()
    need(git("rev-parse","HEAD")==PIN and not git("status","--porcelain","--untracked-files=normal"),
         "needs clean pinned checkout (build outputs must be ignored/outside)")
    graph=Graph(args.graph)
    p=graph.chosen(args.key)
    av=p["argv"]
    need(len(av)>2 and av[1]==STEPS[p["mnemonic"]] and
         not p["discovers_inputs"] and not p["param_files"] and
         not any(x.startswith("@") for x in av[1:]),"unsupported/wrapped/parameterized action")
    env={e["key"]:e["value"] for e in p["environment"]}
    need(env==MALLOC, "unexpected action environment; do not guess or import credentials")
    need(av.count("--threads")==1 and av.count("--output")==1, "must have one threads and output flag")
    i=av.index("--threads")+1
    need(av[i].isdigit(),"non-numeric original worker setting")
    adjusted=av[:]; adjusted[i]=str(args.workers)
    exe=clean_relative(av[0])
    declared=[x["path"] for x in p["inputs"]]
    need(exe in declared or any(e["tree"] and exe.startswith(e["path"]+"/") for e in p["inputs"]),
         "compiler not a declared input")
    outputs=[x["path"] for x in p["outputs"]]
    need(clean_relative(av[av.index("--output")+1]) in outputs, "output flag mismatches action")
    need(all(not (a==b or a.startswith(b+"/") or b.startswith(a+"/"))
             for a in declared for b in outputs),"input/output overlap")
    need(not args.out.resolve().is_relative_to(checkout) and
         not args.out.resolve().is_relative_to(outputbase),"outputs must be independent of checkout/base")
    args.out.mkdir(parents=True,exist_ok=False); work=args.out/"work"; work.mkdir()
    write_json(args.out/"original-action.json",p)
    write_json(args.out/"action-identity.json",{"source":PIN,"graph_sha256":sha(args.graph),
            "original_workers":int(av[i]),"candidate_workers":args.workers,"adjusted_argv":adjusted})
    sizes=sum(f.stat().st_size for e in p["inputs"] for f in
              files_in(authorized_path(execroot/e["path"],(checkout,outputbase))))
    require_disk(work,sizes,args.max_copy_mib)
    for e in p["inputs"]: copied(execroot/e["path"],work/e["path"],(checkout,outputbase))
    before=manifest(work,declared); write_json(args.out/"inputs.before.json",before)
    elf_check(work/exe,static_only=True)
    for e in p["outputs"]:
        dest=work/e["path"]
        need(not dest.exists(),"unclean output")
        (dest if e["tree"] else dest.parent).mkdir(parents=True,exist_ok=True)
    result=run_bounded(sandbox(work,env,exe,adjusted[1:]),args.out,args.cap_mib,args.seconds)
    after=manifest(work,declared); write_json(args.out/"inputs.after.json",after)
    intact=before==after
    actual={s:(work/s).exists() for s in outputs}
    complete=all(actual.values()) and all((work/e["path"]).is_dir() and
             any((work/e["path"]).rglob("*.oantt")) if e["tree"] else
             (work/e["path"]).is_file() and (work/e["path"]).stat().st_size>0
             for e in p["outputs"])
    verdict="ACTION_EXIT_ZERO_CANDIDATE_CACHE" if (result["raw_returncode"]==0 and
                not result["watchdog"] and intact and complete) else "INCOMPLETE_OR_REFUSED"
    write_json(args.out/"disposition.json",dict(status=verdict,inputs_unchanged=intact,
        outputs_present=actual,formal_program_claim="NOT_TESTED"))
    if all(actual.values()): write_json(args.out/"outputs.json",manifest(work,outputs))
    return 0 if verdict.startswith("ACTION_EXIT") else 1

def core(args):
    args.out.mkdir(parents=True,exist_ok=False); work=args.out/"work"; work.mkdir()
    need(sha(args.checker)==args.expect_checker_sha,"checker bytes disagree with pinned receipt")
    theorem=args.cache/"RattleMiniProof.Theorem.oantt"
    need(sha(theorem)==args.expect_theorem_file_sha,"theorem file bytes disagree with pinned receipt")
    fp=cache_fingerprint(args.cache)
    need(fp["sha256"]==args.expect_cache_tree_sha,"complete cache tree digest mismatch")
    require_disk(work,sum(item[1] for item in fp["records"])+args.checker.stat().st_size,
                 args.max_copy_mib)
    write_json(args.out/"original-cache-fingerprint.json",fp)
    shutil.copy2(args.checker,work/"antt-core")
    shutil.copytree(args.cache,work/"cache")
    elf_check(work/"antt-core",static_only=False)
    before=manifest(work,["antt-core","cache"]); write_json(args.out/"inputs.before.json",before)
    command=["--kernel",args.kernel,"-j",str(args.workers),"--process-memory",f"{args.cap_mib}MiB",
       "--step-limit","400000000000","--memory-limit","256GiB","--arena-nodes","4000000000",
       "--allow-native-ext","nat,char,string","--allow-axioms","Prim.Axiom.lem,Prim.Axiom.ac",
       "--show",TARGETS[0],"--show",TARGETS[1],"cache"]
    result=run_bounded(sandbox(work,{"LC_ALL":"C"},"antt-core",command,dynamic=True),
                       args.out,args.cap_mib,args.seconds)
    after=manifest(work,["antt-core","cache"]); write_json(args.out/"inputs.after.json",after)
    lines=(args.out/"stdout.raw").read_text(errors="replace").splitlines()
    modes=[s for s in lines if s.startswith("kernel:")]
    expected=["kernel: new","kernel: proved"] if args.kernel=="both" else ["kernel: "+args.kernel]
    passed=(result["raw_returncode"]==0 and not result["watchdog"] and before==after and
            modes==expected and lines and lines[-1]=="passed" and
            all(any(t in s for s in lines) for t in TARGETS) and
            sum(bool(re.match(r"^-- it rests on .*; axioms: none$",s)) for s in lines)==2 and
            not any(s.startswith(("missing:","not checked:")) and
                    not re.match(r"^not checked: 0 .*",s) for s in lines))
    write_json(args.out/"disposition.json",dict(status="SCOPED_GENERIC_THEOREM_PASS" if passed
             else "INCOMPLETE_OR_REFUSED", kernel=args.kernel, workers=args.workers,
             compiler_satisfies_claim="NOT_TESTED",inputs_unchanged=before==after))
    return 0 if passed else 1

def common(p):
    p.add_argument("--workers",type=int,choices=[1,2],required=True)
    p.add_argument("--cap-mib",type=int,required=True)
    p.add_argument("--seconds",type=int,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--max-copy-mib",type=int,default=4096)

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    sub=ap.add_subparsers(dest="mode",required=True)
    p=sub.add_parser("inventory");p.add_argument("graph",type=Path)
    p=sub.add_parser("fingerprint-cache");p.add_argument("cache",type=Path)
    p=sub.add_parser("action");p.add_argument("graph",type=Path);p.add_argument("key")
    p.add_argument("--checkout",type=Path,required=True);p.add_argument("--output-base",type=Path,required=True)
    p.add_argument("--execroot",type=Path,required=True);common(p)
    p=sub.add_parser("core");p.add_argument("--checker",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True);p.add_argument("--expect-checker-sha",required=True)
    p.add_argument("--expect-theorem-file-sha",required=True);p.add_argument("--expect-cache-tree-sha",required=True)
    p.add_argument("--kernel",choices=["new","proved","both"],required=True);common(p)
    a=ap.parse_args()
    if a.mode=="inventory": print(json.dumps(Graph(a.graph).inventory(),indent=2));return 0
    if a.mode=="fingerprint-cache": print(json.dumps(cache_fingerprint(a.cache),indent=2));return 0
    need(sys.platform=="linux" and os.uname().machine=="x86_64","Linux x86-64 required")
    return action(a) if a.mode=="action" else core(a)
if __name__=="__main__":
    try: sys.exit(main())
    except (RuntimeError,OSError,ValueError,KeyError,RecursionError,struct.error) as e:
        print("PROBE REFUSED:",e,file=sys.stderr);sys.exit(2)
