"""Content-addressed build decisions. Only output files and stamps under build/ are cached."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from fontTools import __version__ as tools_version


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def signature(paths, extra=()):
    # Include file names to detect moves, removals and group membership changes.
    inputs = [(str(p), digest(p)) for p in paths]
    data = [tools_version, sys.version_info[:3], digest(__file__), inputs, extra]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def read_stamp(path):
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_stamp(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as stream:
        json.dump(data, stream, sort_keys=True)
    os.replace(stream.name, path)


def ensure(output, key, action):
    output = Path(output)
    stamp = Path('build/.state') / output.relative_to('build')
    stamp = stamp.with_name(stamp.name + '.json')
    old = read_stamp(stamp)
    if (old.get('inputs') == key and output.is_file()
            and old.get('output') == digest(output)):
        return False
    action()
    write_stamp(stamp, {'inputs': key, 'output': digest(output)})
    print('Updated', output, flush=True)
    return True


def core_inputs(style):
    src = Path('source', style)
    index = Path('aux', style + '.index')
    sheets = {line.split(maxsplit=2)[2] for line in index.read_text().splitlines()}
    groups = json.loads(Path('source/family.json').read_text())
    scripts = {s.capitalize() + '.svg' for names in groups.values() for s in names}
    # Unlisted SVGs must still trigger the outline compiler's coverage checks.
    sheets.update(p.name for p in src.glob('*.svg') if p.name not in scripts)
    paths = [index, Path('aux/compile-outlines.py'), src/'metadata.ttx',
             src/'dictionary.json', src/'extra/notdef.svg']
    if (src/'grouping.json').exists():
        paths.append(src/'grouping.json')
    return paths + [src/name for name in sorted(sheets)]


def core(style, stage):
    import subprocess
    src = Path('source', style)
    cff = Path('build/outlines', style + '.cff')
    if stage == 'outlines':
        output = cff
        script = 'aux/compile-outlines.py'
        inputs = core_inputs(style)
    else:
        output = Path('build/core/opentype', 'NovaKingstonSans-' + style + '.otf')
        script = 'aux/build.py'
        inputs = [script, cff, src/'metadata.ttx', src/'dictionary.json', src/'spacing.fea']
    ensure(output, signature(inputs),
           lambda: subprocess.run([sys.executable, '-B', script, style], check=True))


if __name__ == '__main__':
    core(sys.argv[2], sys.argv[1])
