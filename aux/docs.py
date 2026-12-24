"""Build a self-contained documentation snapshot without changing previous outputs."""
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont


def refresh_diagrams(page, spacing, otf):
    """Preserve the specification's layout and replace the specimen outlines."""
    spacing = re.sub(r'font-size="([0-9.]+)"', r'style="font-size:\1px"', spacing)
    page, count = re.subn(
        r'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1490 1570">.*?</svg>',
        lambda _: spacing, page, flags=re.S)
    if count != 1:
        raise ValueError('Expected one spacing diagram')
    from construction import refresh
    return refresh(page, otf)


def main():
    root = Path.cwd()
    base = root / 'build' / 'docs'
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base, prefix='.stage-') as temp:
        work = Path(temp)
        site = work / 'docs'
        site.mkdir()
        (work / 'tests/results').mkdir(parents=True)
        for name in ('source', 'aux', 'tests/fixtures', 'tests/integration',
                     'tests/optical', 'tests/outline.py', 'tests/manifest.csv'):
            (work / name).symlink_to(root / name)
        if (root / 'resources').is_dir():
            (work / 'resources').symlink_to(root / 'resources')

        def run(script, *args):
            subprocess.run([sys.executable, '-B', script, *args], cwd=work, check=True)

        # Compile privately so even stale release binaries are left untouched.
        from concurrent.futures import ThreadPoolExecutor
        def compile_style(style):
            run('aux/compile-outlines.py', style)
            run('aux/build.py', style)
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(compile_style, ('Regular', 'SemiBold', 'Bold', 'Italic', 'Monospace')))
        run('aux/banner.py', site / 'banner.svg')
        run('tests/integration/spacing.py', '--proof')
        spacing = site / 'spacing.svg'
        (work / 'tests/results/spacing.svg').rename(spacing)
        run('aux/refresh-samples.py', root / 'docs/Specification.html', 'samples.html')
        page = refresh_diagrams((work / 'samples.html').read_text(encoding='utf-8'),
                                spacing.read_text(encoding='utf-8'),
                                work / 'build/core/opentype/NovaKingstonSans-Regular.otf')
        with (site / 'Specification.html').open('x', encoding='utf-8') as output:
            output.write(page)
        run('tests/integration/specimen.py')
        run('tests/optical/offline.py', 'reports')
        (work / 'reports/manual').rename(site / 'manual')
        for name in ('review-24.csv', 'uncovered.csv'):
            (work / 'reports/validation' / name).rename(site / 'manual' / name)
        for svg in site.rglob('*.svg'):
            ET.parse(svg)
        shutil.copyfile(root / 'LICENSE', site / 'LICENSE')
        stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%SZ-')
        target = Path(tempfile.mkdtemp(prefix=stamp, dir=base))
        for item in site.iterdir():
            item.rename(target / item.name)
    print('Documentation written to', target.relative_to(root), flush=True)


if __name__ == '__main__':
    main()
