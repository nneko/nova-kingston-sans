"""Check value, open rings, row arrangement, weight progression and clearance."""
import design_metrics as dm
from pathlib import Path
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.areaPen import AreaPen
import joins,dimples,pinches
from collections import Counter

areas={}
for style in ['Regular','SemiBold','Bold','Italic','Monospace']:
    font=hb.Font(hb.Face(Path(f'build/expanded/NovaKingstonSansExtendedLetters-{style}.otf').read_bytes()))
    for base,limit in [(0x12562,9),(0x12579,9),(0x12582,5)]:
        factor=3 if base==0x12582 else 1
        for n in range(1,limit+1):
            cp=base+n-1
            gid=font.get_nominal_glyph(cp)
            assert gid
            advance=font.get_glyph_h_advance(gid)
            if style=='Monospace':
                assert advance==dm.MONO_ADVANCE
            p=RecordingPen()
            font.draw_glyph_with_pen(gid,p)
            for detector in (joins,dimples,pinches):
                assert not list(detector.scan(p.value)),(style,hex(cp),detector.__name__)
            centers=[]
            signed=[]
            for op,args in p.value:
                if op=='moveTo':
                    b=BoundsPen(None)
                    a=AreaPen(None)
                getattr(b,op)(*args)
                getattr(a,op)(*args)
                if op=='closePath':
                    x,y,r,t=b.bounds
                    assert 0<x<r<advance and 0<=y<t<=1460*(dm.STYLES[style].inherited)+.001
                    centers.append((t+y)/2)
                    signed.append(a.value)
            rows=[1,1] if n==2 and base==0x12562 else [[1],[2],[2,1],[2,2],[3,2],[3,3],[4,3],[4,4],[5,4]][n-1]
            # Cluster within the outline tolerance, independent of decimal ties.
            ycounts=Counter()
            for center in sorted(centers, reverse=True):
                if not ycounts or abs(center-row) >= .01:
                    row=center
                ycounts[row]+=1
            assert list(ycounts.values())==[factor*m for m in rows],(style,hex(cp),ycounts)
            assert min(sum(v>0 for v in signed),sum(v<0 for v in signed))==(n if factor==3 else 0)
            areas[style,cp]=abs(sum(signed))
            if base==0x12579:
                assert areas[style,cp]>areas[style,0x12562+n-1]
for st,cp in areas:
    assert areas['Regular',cp]<areas['SemiBold',cp]<areas['Bold',cp]
print(len(areas),'archaic numeral glyphs checked')
