"""Check all defined dot and cell patterns against the pinned Unicode names."""
import design_metrics as dm
from pathlib import Path
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

def audit(style):
    path=Path('build/expanded',f'NovaKingstonSansExtendedSymbols-{style}.otf')
    font=hb.Font(hb.Face(path.read_bytes()))
    labels={}
    for line in Path('UnicodeData.txt').read_text().splitlines():
        cp,name,*_=line.split(';')
        if name.startswith(('BRAILLE PATTERN','BLOCK SEXTANT-','BLOCK OCTANT-','SEPARATED BLOCK SEXTANT-')):
            labels[int(cp,16)]=name
    assert len(labels)==609
    phonetics='ɐɔɘɥɯɹʇʌʍʎʞ'
    with TTFont(path) as tt:
        gs=tt.getGlyphSet()
        cmap=tt.getBestCmap()
        for cp in list(labels)+list(map(ord,phonetics)):
            buf=hb.Buffer()
            buf.add_str(chr(cp)*2)
            buf.guess_segment_properties()
            hb.shape(font,buf)
            gid=tt.getGlyphID(cmap[cp])
            advance=tt['hmtx'][cmap[cp]][0]
            assert advance>0 and gid
            assert [(g.codepoint,p.x_advance) for g,p in zip(buf.glyph_infos,buf.glyph_positions)]==[(gid,advance)]*2,(style,cp)
            if style=='Monospace' or cp in labels:assert advance==(dm.MONO_ADVANCE if style=='Monospace' else 1728)
            if cp not in labels:continue
            label=labels[cp]
            wanted=set(label.split('-')[-1]) if '-' in label else set()
            if label.startswith('BRAILLE'):
                positions=[(x,y) for y in (1340,840,340,-160) for x in (480,1120)]
                order='14253678'
            else:
                rows=4 if 'OCTANT' in label else 3
                positions=[(x,1600-(r+.5)*2000/rows) for r in range(rows) for x in (400,1200)]
                order='12345678'[:2*rows]
            for digit,point in zip(order,positions):
                # Probe both sides of the centre. A ray through a cubic
                # endpoint is ambiguous after conversion to fixed point.
                scale=dm.STYLES[style].inherited
                for dy in (-1,1):
                    pen=PointInsidePen(gs,(point[0]*scale,(point[1]+dy)*scale))
                    gs[cmap[cp]].draw(pen)
                    assert bool(pen.getResult())==(digit in wanted),(style,hex(cp),digit,dy)
    print(style,len(labels),'cell patterns and',len(phonetics),'phonetic mappings checked')

if __name__=='__main__':
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        audit(style)
