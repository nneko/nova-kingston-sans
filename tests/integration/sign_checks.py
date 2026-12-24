"""Check vertical stems after removing only the intended family italic angle."""
import math
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
import pathops

areas={}
for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
    f=TTFont(Path('build/core/opentype')/('NovaKingstonSans-'+style+'.otf'))
    cmap=f.getBestCmap()
    glyphs=f.getGlyphSet()
    slope=math.tan(math.radians(10)) if style=='Italic' else 0
    for cp in (35,0x2031,0x203d,0x20bf,0x2120,0x2303,0x2304):
        rec=RecordingPen()
        glyphs[cmap[cp]].draw(TransformPen(rec,(1,0,-slope,1,0,0)))
        p=pathops.Path()
        rec.replay(p.getPen())
        bounds=BoundsPen(None)
        rec.replay(bounds)
        x,y,X,Y=bounds.bounds
        assert x<X and y<Y and p.area>0 and glyphs[cmap[cp]].width>0
        areas.setdefault(cp,[]).append(p.area)
        if cp!=35:continue
        walls=[]
        for op,pts in rec.value:
            if op=='lineTo':
                dx,dy=pts[0][0]-prev[0],pts[0][1]-prev[1]
                if abs(dy)>100:
                    assert abs(dx)<.002,(style,dx,dy)
                    walls.append(prev[0])
            if pts:prev=pts[-1]
        assert len(walls)>=8 and len(set(round(v,2) for v in walls))==4,(style,walls)
        assert len(p)==2
    print(style,'number sign angle verified and six internal glyphs checked')
for cp,(r,s,b,i,m) in areas.items():
    assert s>=.995*r and b>=.995*s,(cp,r,s,b)
