"""Semantic geometry checks for Modifier Tone Letters and separated symbols."""
import design_metrics as dm
from math import radians, tan
from pathlib import Path
from fontTools.pens.recordingPen import RecordingPen, replayRecording
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from design_rules import STYLES, pieces
from joins import scan as joins
from dimples import scan as dimples
from pinches import scan as pinches

def verify(font, style):
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    slope = tan(radians(10)) if style == 'Italic' else 0
    width = dict(zip(STYLES, [170,216,242,170,190.4]))[style]
    bar = dict(zip(STYLES, [153.94,190.19,208.68,153.94,153.94]))[style]
    seen = set()

    def boxes(cp):
        name = cmap[cp]
        advance = font['hmtx'][name][0]
        p = RecordingPen()
        from fontTools.pens.transformPen import TransformPen
        k = 1 / (dm.STYLES[style].inherited)
        glyphs[name].draw(TransformPen(p,(k,0,0,k,0,0)))
        assert p.value and not any(list(scan(p.value)) for scan in (joins,dimples,pinches)), (style,cp)
        ink = BoundsPen(None)
        replayRecording(p.value,ink)
        assert 0 < ink.bounds[0] < ink.bounds[2] < advance*k,(style,cp,ink.bounds)
        if style == 'Monospace':
            assert advance == dm.MONO_ADVANCE
        key = repr(p.value)
        assert key not in seen,(style,cp,'duplicate drawing')
        seen.add(key)
        result = []
        for contour in pieces(p.value):
            bounds = BoundsPen(None)
            replayRecording(contour,TransformPen(bounds,(1,0,-slope,1,730*slope-advance*k/2,0)))
            result.append(bounds.bounds)
        return result

    for i in range(8):
        shapes = boxes(0xA700+i)
        assert len(shapes) == 1+i%2
        x,y,r,t = shapes[0]
        assert abs((y+t)/2-(350 if i//2 in (0,3) else 1190))<.01
        assert ((x+r)>0)==(i<4)
        if i%2:
            assert shapes[1][3]<y

    for i in range(15):
        shapes=boxes(0xA708+i)
        x,y,r,t=shapes[0]
        assert abs(y)<.01 and abs(t-1460)<.01
        if i<10:
            assert abs(r-x-width)<.01
            l,b,a,h=shapes[1]
            assert (a<x if i<5 else l>r)
            assert abs(a-l-(h-b))<.01
            assert abs((b+h)/2-(1460-365*(i%5)))<=width*.56+.01
        else:
            assert len(shapes)==1 and x<0<r

    for mask in range(1,16):
        shapes=boxes(0x1CC20+mask)
        actual=0
        for x,y,r,t in shapes:
            assert (x*r>0 and (y-730)*(t-730)>0 and abs((r-x)-(t-y))<.01)
            actual |= 1 << (int(x>0)+2*int(t<730))
        assert actual==mask and len(shapes)==bin(mask).count('1')
    for cp in (0x1CC40,0x1CC41,0x1CC44,0x1CC45):
        shapes=boxes(cp)
        assert len(shapes)==(2 if cp<0x1CC44 else 4)
        for x,y,r,t in shapes:
            assert abs((r-x-width) if cp in (0x1CC41,0x1CC44) else (t-y-bar))<.01
    rings=boxes(0x1CC88)
    assert len(rings)==4 and rings[0][2]<rings[2][0]
    for x,y,r,t in rings:
        assert abs((r-x)-(t-y))<.01 and abs(y+t-1460)<.01
    assert len(seen)==43

if __name__=='__main__':
    for style in STYLES:
        with TTFont(Path('build/expanded',f'NovaKingstonSansExtendedSymbols-{style}.otf')) as font:
            verify(font,style)
        print(style,'43 original notation drawings checked')
