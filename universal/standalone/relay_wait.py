"""082. Bound the local relay by elapsed time. Preserve the published 050 source."""
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ORIGINAL = Path(__file__).resolve().parents[1]/"memory/relay.c"
PIN = "3f360a2a358eb731ecf810e1a3163200ab4a9fc0285edc4611a854cc2c2291e8"
WAIT = r"""
    struct timespec start, now;
    if (clock_gettime(CLOCK_MONOTONIC, &start)) abort();
    for (;;) {
        for (unsigned i = 0; i < SPINS; i++) {
            if (atomic_load_explicit(&flag, order) == target) return;
            if (i % 256 == 255) sched_yield();
        }
        if (clock_gettime(CLOCK_MONOTONIC, &now)) abort();
        if (now.tv_sec - start.tv_sec > 10 ||
            (now.tv_sec - start.tv_sec == 10 && now.tv_nsec >= start.tv_nsec)) {
            if (atomic_load_explicit(&flag, order) == target) return;
            fprintf(stderr, "relay timeout waiting for flag %u\n", target);
            _Exit(124);
        }
    }
"""


def local_source(tmp):
    data = ORIGINAL.read_bytes()
    if sha256(data).hexdigest() != PIN:
        raise ValueError("review changed 050 source")
    text = data.decode().replace("#include <sched.h>", "#include <sched.h>\n#include <time.h>")
    start = text.index("{", text.index("static void wait_for(")) + 1
    end = text.index("\n}", start)
    dest = tmp/"relay-clock.c"
    dest.write_text(text[:start] + WAIT.rstrip() + text[end:])
    return dest


def controls(tmp):
    text = local_source(tmp).read_text()
    for name, old, new, expected in [
        ("stalled", "wait_for(2,", "wait_for(3,", (124, "", "relay timeout waiting for flag 3\n")),
        ("wrong", "&payload, i,", "&payload, i + 1,", (1, "rounds=100000 stale=100000\n", "")),
    ]:
        if text.count(old) != 1:
            raise ValueError(old)
        src = tmp/(name + ".c")
        src.write_text(text.replace(old,new))
        exe = tmp/name
        subprocess.run(["gcc","-std=c11","-pthread","-O3","-Wall","-Wextra","-Werror",
                        "-fsanitize=undefined","-fno-sanitize-recover=undefined",src,"-o",exe],
                       check=True,timeout=60)
        p = subprocess.run([exe],text=True,capture_output=True,timeout=60)
        if (p.returncode,p.stdout,p.stderr) != expected:
            raise RuntimeError(p)
        print(name,"exit",p.returncode,(p.stderr or p.stdout).strip(),flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        controls(Path(folder))
