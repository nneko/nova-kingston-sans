"""Build a self-contained documentation snapshot without changing previous outputs."""
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

def main():
    root = Path.cwd()
    base = root / 'build' / 'docs'
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base, prefix='.stage-') as temp:
        work = Path(temp)
        site = work / 'docs'
        site.mkdir()
        for name in ('banner.svg','spacing.svg','Specification.html'):
            shutil.copyfile(base / name, site / name)
        shutil.copytree(base / 'samples', site / 'samples')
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
