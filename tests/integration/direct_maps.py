"""Validate direct character mapping against pinned Unicode and master TTX."""
import design_metrics as dm
from pathlib import Path
from xml.etree import ElementTree as ET
from fontTools.ttLib import TTFont
import uharfbuzz as hb

def verify(st,group,scripts):
    otf=Path('build/expanded',f'NovaKingstonSans{group}-{st}.otf')
    hbfont=hb.Font(hb.Face(otf.read_bytes()))
    with TTFont(otf) as font:
        cmap=font.getBestCmap()
        seen=set()
        for sc in scripts:
            stem=Path('source',st,sc.capitalize())
            maps={int(m.get('code'),16):m.get('name') for m in ET.parse(stem.with_suffix('.ttx')).iter('map')}
            assert maps and not seen.intersection(maps)
            seen.update(maps)
            for cp,name in maps.items():
                assert cmap.get(cp)==name,(st,sc,cp,name)
                gid=hbfont.get_nominal_glyph(cp)
                assert gid and gid==font.getGlyphID(name)
                if st=='Monospace':
                    assert hbfont.get_glyph_h_advance(gid) in (0,dm.MONO_ADVANCE),(cp,name)
            run=[c for c in sorted(maps) if font['hmtx'][maps[c]][0]>0]
            for start in range(0,len(run),128):
                buf=hb.Buffer()
                buf.add_codepoints(run[start:start+128])
                buf.guess_segment_properties()
                hb.shape(hbfont,buf)
                assert all(g.codepoint for g in buf.glyph_infos),(st,sc,start)
    return len(seen)
