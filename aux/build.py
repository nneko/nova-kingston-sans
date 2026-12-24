"""Assemble the OpenType font from the generated CFF, metadata and layout."""
from pathlib import Path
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
f['CFF '] = DefaultTable('CFF ')
f['CFF '].data = Path('build/outlines', style + '.cff').read_bytes()
addOpenTypeFeatures(f, str(src/'spacing.fea'), tables=['GPOS'])
p = Path('build/core/opentype', 'NovaKingstonSans-' + style + '.otf')
p.parent.mkdir(parents=True, exist_ok=True)
with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as out:
    f.save(out)
os.replace(out.name, p)
print(style, len(f.getBestCmap()))
