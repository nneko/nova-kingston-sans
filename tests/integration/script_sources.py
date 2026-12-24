"""Verify every script source against its actual CFF contours and advances."""
from pathlib import Path
from xml.etree import ElementTree as ET
from fontTools.pens.recordingPen import RecordingPen
import sys
sys.path.insert(0, str(Path('aux').resolve()))
from nks_jobs import ordered
from nks_vectors import vectors
from nks_mappings import mappings
from fontTools.ttLib import TTFont
import json
sys.path.insert(0,"aux")
sys.path.insert(0,"tests/integration")
from site_evidence import contours, segments, invalid
from curve_review import loop
import math
import uharfbuzz as hb

def normalized(commands):
    start=last=None
    for op,points in commands:
        if op=='moveTo':
            assert start is None
            start=points[0]
        elif op=='closePath':
            assert start is not None
            if math.dist(last,start)>.001:
                yield 'lineTo',(start,)
            start=None
        else:
            assert op in ('curveTo','lineTo') and start is not None
            if op=='lineTo' and math.dist(last,points[0])<.001:
                continue
        if points:
            last=points[-1]
        yield op,points
    assert start is None

def contour(commands):
    # CFF combines forward collinear line segments into one line.
    out=[]
    for op,points in normalized(commands):
        if op=='lineTo' and out[-1][0]=='lineTo':
            a,b,c=map(lambda p:complex(*p),[out[-2][1][-1],out[-1][1][-1],points[0]])
            if abs(a-b)+abs(b-c)-abs(c-a)<1e-10 and abs(((b-a).conjugate()*(c-a)).imag)<1e-6:
                out.pop()
        out.append((op,points))
    return out

def audit(style):
    count=0
    for suffix,scripts in json.loads(Path('source/family.json').read_text()).items():
        file=Path('build/expanded',f'NovaKingstonSans{suffix}-{style}.otf')
        font=hb.Font(hb.Face(file.read_bytes()))
        with TTFont(file) as t:
            for script in scripts:
                stem=Path('source',style,script.capitalize())
                _,widths=mappings(stem.with_suffix('.ttx'))
                for name, _, _, commands in vectors(stem.with_suffix('.svg')):
                    key=style,script,name
                    gid=t.getGlyphID(name)
                    assert font.get_glyph_h_advance(gid)==widths[name],key
                    a,b=RecordingPen(),RecordingPen()
                    a.value=commands
                    for index,part in enumerate(contours(a.value)):
                        edges=list(segments(part))
                        for j,edge in enumerate(edges):
                            if len(edge)==4 and loop(edge):
                                raise ValueError((key,index,j,'interior cubic crossing'))
                        error=invalid(edges)
                        if error:
                            raise ValueError((key,index,error))
                    font.draw_glyph_with_pen(gid,b)
                    expected,actual=contour(a.value),contour(b.value)
                    assert len(expected)==len(actual),(key,len(expected),len(actual))
                    for (op,p),(other,q) in zip(expected,actual):
                        assert op==other and len(p)==len(q),key
                        assert all(math.dist(x,y)<.01 for x,y in zip(p,q)),key
                    count+=1
    print(style,count,'script glyph programs checked')

if __name__=='__main__':
    list(ordered(audit, ['Regular','SemiBold','Bold','Italic','Monospace']))
