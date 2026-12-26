"""Check number, width and orientation of the Egyptian tally strokes."""
import design_metrics as dm
from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb
from pathlib import Path
from math import tan,radians
for st,w,h in zip(['Regular','SemiBold','Bold','Italic','Monospace'],[170,216,242,170,190.4],[154,190,209,154,154]):
    factor=dm.STYLES[st].inherited
    w,h=w*factor,h*factor
    f=hb.Font(hb.Face(Path('build/expanded',f'NovaKingstonSansExtendedHistoric-{st}.otf').read_bytes()))
    for cp in range(0x133fa,0x1340d):
        vertical=cp<0x13404
        count=(cp-0x133f9 if cp<0x13403 else 5) if vertical else cp-0x13403
        p=RecordingPen()
        gid=f.get_nominal_glyph(cp)
        f.draw_glyph_with_pen(gid,p)
        assert sum(op=='moveTo' for op,_ in p.value)==count,(st,cp)
        if st=='Monospace':
            assert f.get_glyph_h_advance(gid)==dm.MONO_ADVANCE
        for op,pts in p.value:
            if op=='moveTo':
                vertices=[]; arcs=0
            if op=="curveTo": arcs+=1
            vertices.extend((x-y*(tan(radians(10)) if st=='Italic' else 0),y) for x,y in pts)
            if op=='closePath':
                x,y=zip(*vertices)
                assert arcs==4 and len(vertices) in (17,18),(st,cp,len(vertices))
                thickness=max(x)-min(x) if vertical else max(y)-min(y)
                assert abs(thickness-(w if vertical else h))<.01,(st,cp,thickness)
    print(st,'19 tally signs checked')
