"""Runic counters, detached strokes, advance clearance and smooth joins."""
from pathlib import Path
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.areaPen import AreaPen
import uharfbuzz as hb
import joins, dimples, pinches

reference = {}
mass = {}
for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
    font = hb.Font(hb.Face(Path(f'build/expanded/NovaKingstonSansExtendedLetters-{style}.otf').read_bytes()))
    for cp in range(0x16A0, 0x16F9):
        gid = font.get_nominal_glyph(cp)
        assert gid, (style,hex(cp))
        width = font.get_glyph_h_advance(gid)
        if style == 'Monospace':
            assert width == 1600
        pen = RecordingPen()
        font.draw_glyph_with_pen(gid,pen)
        bounds = BoundsPen(None)
        pen.replay(bounds)
        assert 0 < bounds.bounds[0] < bounds.bounds[2] < width
        for scan in (joins,dimples,pinches):
            defects = list(scan.scan(pen.value))
            assert not defects, (style,hex(cp),scan.__name__,defects[:3])
        areas = []
        for op,pts in pen.value:
            if op == 'moveTo':
                part = AreaPen(None)
            getattr(part,op)(*pts)
            if op == 'closePath':
                areas.append(part.value)
        assert areas and all(areas)
        winding = sorted(a>0 for a in areas)
        assert reference.setdefault(cp,winding) == winding, (style,hex(cp))
        if cp in (0x16B8,0x16E4):
            assert len(areas)==3 and len(set(winding))==2
        if cp in (0x16A3,0x16C3,0x16EC):
            assert len(areas)==2 and len(set(winding))==1
        mass[style,cp] = abs(sum(areas))
for cp in reference:
    assert mass['Regular',cp] < mass['SemiBold',cp] < mass['Bold',cp],hex(cp)
print('Runic contour topology, joins, clearance and weight verified for 445 glyphs')
