"""Build a bounded Windows Words integration from exact, unmodified upstream method bodies.
The Windows reserve/commit/drop adapter is experimental and is NOT the trusted judge.
"""
import hashlib, pathlib, subprocess, sys

def git_blob(path, expected):
    data = subprocess.check_output(["git", "show", "HEAD:" + path])
    digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if digest != expected: raise RuntimeError((path, digest, expected))
    return data

base = pathlib.Path(__file__).resolve().parent
out = pathlib.Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
raw = git_blob("antt/kernels/judge/src/raw.rs", "82ede8ca0d5a68c4d1ff4817ff4511052cad45fd").decode("utf-8")
body = git_blob("antt/kernels/judge/src/term.rs", "fc1372c412bdd1337623dde53104e1dc1b0bf9e5")
def cut(a,b):
    assert raw.count(a)==1 and raw.count(b)==1, (a,b)
    i,j=raw.index(a),raw.index(b)
    assert i<j
    return raw[i:j]
pieces = [
  cut("/// What threads write, on cache lines of its own.", "impl Words {\n    /// At most"),
  "impl Words {\n",
  cut("    /// Whether the places below `end` are there.", "    /// Gives back the pages of a chunk's free part."),
  cut("    /// Writes `head` and `tail`, and gives the place of `head`.", "/// For the tests, in which Miri judges each call."),
  cut("fn fetch<T>(_at: *const T) {", "/// Words read as a type that is one word."),
]
(out/"upstream.rs").write_text("".join(pieces),encoding="utf-8")
(out/"judge-source.bin").write_bytes(body)
(out/"experiment.rs").write_bytes((base/"harness.rs").read_bytes())
print("raw_blob=82ede8ca0d5a68c4d1ff4817ff4511052cad45fd input_blob=fc1372c412bdd1337623dde53104e1dc1b0bf9e5")
print("input_sha256=%s input_bytes=%d" % (hashlib.sha256(body).hexdigest(), len(body)))
