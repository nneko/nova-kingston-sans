"""Assemble the OpenType font from the generated CFF, metadata and layout."""
from pathlib import Path
import json
import os
import sys
import tempfile
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.feaLib.builder import addOpenTypeFeatures

style = sys.argv[1]
src = Path('source') / style
f = TTFont(cfg={"fontTools.ttLib.tables.otBase:USE_HARFBUZZ_REPACKER": False}, recalcBBoxes=False, recalcTimestamp=False)
f.importXML(str(src/'metadata.ttx'))
# Reject mixed source layers before producing the expanded family.
revision = f['head'].fontRevision
version = json.loads((src / 'dictionary.json').read_text())['version']
if revision != 2.0 or version != '2.0.0':
    raise ValueError(f'{src}: expected metadata.ttx head.fontRevision=2.0 and '
                     f'dictionary.json version=2.0.0, got {revision!r} and {version!r}')
f['CFF '] = DefaultTable('CFF ')
f['CFF '].data = Path('build/outlines', style + '.cff').read_bytes()
addOpenTypeFeatures(f, str(src/'spacing.fea'), tables=['GPOS'])
p = Path('build/core/opentype', 'NovaKingstonSans-' + style + '.otf')
p.parent.mkdir(parents=True, exist_ok=True)
with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as out:
    f.save(out)
try:
    with TTFont(out.name, lazy=True) as built:
        actual = built['head'].fontRevision, built['CFF '].cff[0].version
        if actual != (revision, version):
            raise ValueError(f'{p}: expected head/CFF {(revision, version)!r}, got {actual!r}')
        for key, expected in [(3, version + ';NOVA;' + p.stem), (5, 'Version ' + version)]:
            records = [r.toUnicode() for r in built['name'].names if r.nameID == key]
            if not records or set(records) != {expected}:
                raise ValueError(f'{p}: name ID {key} expected {expected!r}, got {records!r}')
    os.replace(out.name, p)
finally:
    Path(out.name).unlink(missing_ok=True)
print(style, len(f.getBestCmap()))
