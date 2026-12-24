"""Check detached marks preserve the approved base, waist and arm curvature."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from design_rules import STYLES
from script_sources import normalized

def read(font,c):
    pen=RecordingPen()
    name=font.getBestCmap()[ord(c)]
    font.getGlyphSet()[name].draw(pen)
    return list(normalized(pen.value)),font['hmtx'][name][0]

for style in STYLES:
    with TTFont(Path('build/expanded',f'NovaKingstonSansExtendedLetters-{style}.otf')) as f:
        for base,derived in [('K','ḰḲḴ'),('B','ḂḄḆ')]:
            source,width=read(f,base)
            for c in derived:
                composite,advance=read(f,c)
                assert advance==width and len(composite)>len(source),(style,c)
                assert composite[len(source)][0]=='moveTo'
                for (op,a),(other,b) in zip(source,composite):
                    assert op==other and len(a)==len(b),(style,c)
                    assert all(abs(x-y)<.01 for p,q in zip(a,b) for x,y in zip(p,q)),(style,c)
    print(style,'accented B and K verified')
