"""A mapped printing character must have actual ink in every companion file."""
from pathlib import Path
import json
import uharfbuzz as hb

# Grapheme joiner, Hangul fillers and Braille blank have no visible ink.
blank={0x034F,0x115F,0x1160,0x3164,0xFFA0,0x2800}
for line in Path('UnicodeData.txt').read_text().splitlines():
    cp,name,category,*_=line.split(';')
    if category in {'Zs','Zl','Zp','Cf','Cc'}:
        blank.add(int(cp,16))
for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
    checked=0
    for suffix in json.loads(Path('source/family.json').read_text()):
        font=hb.Font(hb.Face(Path('build/expanded',f'NovaKingstonSans{suffix}-{style}.otf').read_bytes()))
        for cp in font.face.unicodes:
            if cp in blank:
                continue
            gid=font.get_nominal_glyph(cp)
            assert gid,(style,suffix,hex(cp),'notdef')
            ext=font.get_glyph_extents(gid)
            assert ext and ext.width and ext.height,(style,suffix,hex(cp),'blank')
            checked+=1
    print(style,checked,'visible mappings checked including shared characters')
