"""Export a clean Linux checkout as a Windows snapshot. Run from repo root."""
from bisect import bisect_left
from pathlib import Path
import hashlib, json, subprocess, sys, zipfile
from check import inspect, tests

rust = 'antt/crates/antt-refiner/src/'
cube = 'cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt'
rename = {rust+'con.rs': rust+'constructor_rules.rs',
          'antt/mathlib/third_party/mathlib/src/Names/Con.antt':
          'antt/mathlib/third_party/mathlib/src/Names/CongruenceNames.antt'}
for base in ('antt/port/', 'antt/third_party/'):
    rename[base+cube] = base+cube.replace('*', '_star')


def build(out):
    tests()
    root = Path.cwd()
    git = lambda *args: subprocess.check_output(['git', *args]).decode()
    if git('status','--porcelain','--untracked-files=no'):
        raise ValueError('Use a clean checkout')
    paths = set(git('ls-files','-z').split('\0')[:-1])
    ordered = sorted(paths)
    issues = inspect(ordered)
    if issues != sorted(('invalid', path) for path in rename):
        raise ValueError(issues)
    links, files, mappings = {}, {}, {}

    def add(path, name, ancestors):
        actual = (root/path).resolve(strict=True).relative_to(root).as_posix()
        if actual in ancestors:
            raise ValueError('link cycle '+path)
        if (root/path).is_symlink():
            links[path] = actual
        if (root/actual).is_dir():
            print('directory alias', path, actual, flush=True)
            # A directory's tracked descendants form one contiguous sorted range.
            prefix = actual + '/'
            start = bisect_left(ordered, prefix)
            if start == len(ordered) or not ordered[start].startswith(prefix):
                raise ValueError('directory alias without tracked members: '+path)
            parents = ancestors | {actual}
            for i in range(start, len(ordered)):
                child = ordered[i]
                if not child.startswith(prefix):
                    break
                add(child, name+'/'+child[len(prefix):], parents)
            return
        if path in rename:
            name = name.rsplit("/", 1)[0] + "/" + rename[path].rsplit("/", 1)[1]
            mappings[name] = path
        if actual not in paths or name in files:
            raise ValueError(path)
        files[name] = actual

    for path in ordered:
        add(path, rename.get(path,path), set())
    issues = inspect(files)
    if issues:
        raise ValueError(issues)
    hashes = {}
    with zipfile.ZipFile(out, 'x', zipfile.ZIP_DEFLATED, compresslevel=2) as z:
        for name, source in files.items():
            data = Path(source).read_bytes()
            if source == rust+'lib.rs':
                if data.count(b'mod con;') != 1:
                    raise ValueError('unexpected module declaration')
                data = data.replace(b'mod con;', b'#[path = "constructor_rules.rs"]\nmod con;')
            z.writestr(name, data)
            hashes[name] = hashlib.sha256(data).hexdigest()
    info = dict(commit=git('rev-parse','HEAD').strip(), tracked=len(paths),
                aliases=links, renamed=mappings, hashes=hashes)
    Path(str(out)+'.json').write_text(json.dumps(info, sort_keys=True))
    print('tracked',len(paths),'aliases',len(links),'exported',len(files))


def verify(out):
    info = json.loads(Path(str(out)+'.json').read_text())
    dest = Path('snapshot')
    dest.mkdir()
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        if len(set(names)) != len(names) or set(names) != set(info['hashes']) or inspect(names):
            raise ValueError('unexpected paths')
        for name in names:
            if name.startswith('/') or any(p in ('', '.', '..') for p in name.split('/')):
                raise ValueError(name)
            path = dest/name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f:
                f.write(z.read(name))
    for name, digest in info['hashes'].items():
        if hashlib.sha256((dest/name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    print('verified',len(names),'files from',info['commit'])


if __name__ == '__main__':
    {'build':build, 'verify':verify}[sys.argv[1]](sys.argv[2])
