"""Local Linux x86-64 execution of pinned research tools with isolated writes."""
from pathlib import Path
import ctypes as C
from tempfile import TemporaryFile
import subprocess
import sys

def run(binary, args=(), src=None, output=None, timeout=300, data=None):
    # No network namespace is available on the review host. Block socket creation.
    lib = C.CDLL('libseccomp.so.2')
    lib.seccomp_init.restype = C.c_void_p
    ctx = C.c_void_p(lib.seccomp_init(0x7fff0000))
    if not ctx: raise RuntimeError("seccomp")
    with TemporaryFile() as policy:
        try:
            for call in (b'socket', b'socketpair', b'io_uring_setup'):
                nr = lib.seccomp_syscall_resolve_name(call)
                if nr < 0 or lib.seccomp_rule_add(ctx, 0x50001, nr, 0):
                    raise RuntimeError(call)
            if lib.seccomp_export_bpf(ctx,policy.fileno()):
                raise RuntimeError("filter")
        finally:
            lib.seccomp_release(ctx)
        policy.seek(0)
        cmd = ['bwrap','--unshare-user','--unshare-pid','--unshare-ipc','--unshare-uts',
               '--die-with-parent','--new-session','--proc','/proc','--remount-ro','/proc','--cap-drop','ALL','--clearenv',
               '--setenv','LC_ALL','C','--setenv','HOME','/tmp','--tmpfs','/tmp','--dev','/dev',
               '--ro-bind',str(Path(binary).resolve()),'/app','--seccomp',str(policy.fileno())]
        if src is not None:
            cmd += ['--ro-bind',str(Path(src).resolve()),'/src']
        if output is not None:
            cmd += ['--bind',str(Path(output).resolve()),'/out']
        return subprocess.run([*cmd,'--chdir','/src' if src else '/tmp','/app',*args],
                          pass_fds=(policy.fileno(),),capture_output=True,input=data,
                          stdin=subprocess.DEVNULL if data is None else None,
                          timeout=timeout)
