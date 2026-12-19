"""Run on Linux with Python 3 and Git. Uses a temporary repository."""
import sys
import tempfile, os, subprocess, zipfile, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
from export import build, verify, rename, rust
def git(*args):
    subprocess.run(['git',*args],check=True)
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git('init','-q')
    for p in rename:
        f=Path(p)
        f.parent.mkdir(exist_ok=True,parents=True)
        f.write_bytes(b'data')
    Path(rust+'lib.rs').write_text('mod con;')
    Path('regular').mkdir(); Path('regular/test').write_text('hello'); Path('alias').symlink_to('regular')
    Path('other').symlink_to(rust)
    Path('regular-more').mkdir()
    Path('regular-more/ignore').write_text('different prefix')
    Path('regular0').mkdir()
    Path('regular0/ignore').write_text('also different')
    Path('subtree').mkdir()
    Path('subtree/nested').symlink_to('../regular')
    Path('parent').symlink_to('subtree')
    git('add','.')
    git('-c','user.name=Test','-c','user.email=test@example.org','commit','-qm','test')
    build('fixture.zip')
    verify('fixture.zip')
    assert Path('snapshot/alias/test').read_text() == 'hello'
    assert Path('snapshot/parent/nested/test').read_text() == 'hello'
    assert sorted(p.name for p in Path('snapshot/alias').iterdir()) == ['test']
    assert Path('snapshot/other/constructor_rules.rs').read_bytes() == b'data'
    import shutil
    assert 'constructor_rules.rs' in Path('snapshot',rust,'lib.rs').read_text()
    manifest = Path('fixture.zip.json')
    orig = json.loads(manifest.read_text())
    for test in ('missing','tamper','extra'):
        shutil.rmtree('snapshot')
        altered = orig['hashes'].copy()
        if test == 'missing': del altered['alias/test']
        if test == 'tamper': altered['alias/test']='0'*64
        if test == 'extra': altered['not-tracked']='0'*64
        manifest.write_text(json.dumps(dict(orig,hashes=altered)))
        try: verify('fixture.zip')
        except ValueError: print('rejected',test)
        else: raise AssertionError(test)
    # Only the links belong to Git. Neither target provides a tracked member.
    for name in ('empty', 'untracked'):
        directory = Path(name)
        directory.mkdir()
        if name == 'untracked':
            (directory/'local-only').write_text('untracked')
        link = Path('missing')
        link.symlink_to(name)
        git('add', 'missing')
        git('-c','user.name=Test','-c','user.email=test@example.org','commit','-qm',name)
        try:
            build('omission.zip')
        except ValueError as error:
            if str(error) != 'directory alias without tracked members: missing':
                raise
            print('rejected',name,'directory target')
        else:
            raise AssertionError(name)
        link.unlink()
