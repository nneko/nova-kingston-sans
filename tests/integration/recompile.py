from fontTools.ttLib import TTFont
from pathlib import Path
from io import BytesIO
for p in sorted(Path('build/core/opentype').glob('*.otf')):
 f=TTFont(p,recalcTimestamp=False,cfg={"fontTools.ttLib.tables.otBase:USE_HARFBUZZ_REPACKER": False}, recalcBBoxes=False)
 for tag in f.reader.keys():f[tag]
 stream=BytesIO();f.save(stream)
 g=TTFont(stream,checkChecksums=2)
 assert g.getBestCmap()==f.getBestCmap() and g['hmtx'].metrics==f['hmtx'].metrics
 assert g.reader['CFF ']==f.reader['CFF ']
 print(p.name,'recompiled',flush=True)
