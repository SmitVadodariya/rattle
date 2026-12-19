"""Conservative Windows path checks for tracked Git entries."""
import re
import subprocess

device = re.compile(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³]', re.I)


def inspect(paths):
    seen = {}
    issues = set()
    for path in paths:
        parts = path.split('/')
        for i, part in enumerate(parts, 1):
            prefix = '/'.join(parts[:i])
            if (device.fullmatch(part.split('.')[0].rstrip(' ')) or
                    re.search(r'[\x00-\x1f<>:"\\|?*]|[ .]$', part)):
                issues.add(('invalid', prefix))
            key = prefix.casefold()
            kind = 'file' if i == len(parts) else 'directory'
            old, role = seen.setdefault(key, (prefix, kind))
            if old != prefix or role != kind:
                issues.add(('collision', old, prefix))
    return sorted(issues)


def tests():
    assert not inspect(['foo/auxiliary.rt', 'foo/com10', 'lib/nulled', 'x/console'])
    for bad in ['NUL.rt', 'a/aux/b', 'prn .rs', 'COM¹', 'Lpt9.c', 'x.', 'a ', 'a:b', 'a?b']:
        assert inspect([bad]), bad
    for pair in [('src/Foo','src/foo'), ('Dir/x','dir/y'), ('Foo','foo/bar')]:
        assert inspect(pair), pair


if __name__ == '__main__':
    tests()
    paths = subprocess.check_output(['git','ls-files','-z']).decode().split('\0')[:-1]
    issues = inspect(paths)
    print(len(paths), 'paths;', len(issues), 'issues')
    for issue in issues:
        print(*issue)
    raise SystemExit(bool(issues))
