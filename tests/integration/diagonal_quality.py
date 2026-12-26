"""Check the four uninterrupted v flanks, mirrored terminals and sample scaling."""
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path

def check_v(commands):
    from design_rules import design_units
    commands = design_units(commands, "Bold")
    edges = []
    for op, pts in commands:
        if op == 'moveTo':
            start = prev = complex(*pts[0])
        else:
            edge = [prev, start] if op == 'closePath' else [prev, *(complex(*p) for p in pts)]
            if abs(edge[-1]-prev) > .001:
                edges.append(edge)
            prev = edge[-1]
    limbs = [e for e in edges if len(e)==2 and abs((e[1]-e[0]).imag)>500]
    assert len(limbs)==4, 'Interrupted or bowed diagonal'
    assert len(edges)==10
    for a,b in zip(edges,edges[1:]+edges[:1]):
        u,v=a[-1]-a[-2],b[1]-b[0]
        if a in limbs and b in limbs:
            assert 300<=a[-1].imag<=360
        else:
            assert abs(math.atan2((u.conjugate()*v).imag,(u.conjugate()*v).real)) < .001
    x=edges[0][0].real
    for left,right in zip(edges,reversed(edges)):
        assert len(left)==len(right)
        for a,b in zip(left,reversed(right)):
            assert abs(a+b.conjugate()-2*x)<.01
    assert abs(max(e[0].imag for e in edges)-1020)<.01 and min(e[0].imag for e in edges)==0

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen

def cells(svg):
    labels=[g for g in ET.fromstring(svg).iter('{http://www.w3.org/2000/svg}g') if g.get('aria-label')]
    assert len(labels)==18,len(labels)
    boxes=[]
    for g in labels:
        row=float(g.get('transform').split()[1][:-1])
        prev=0
        for component in g:
            bounds=BoundsPen(None)
            for path in component.iter('{http://www.w3.org/2000/svg}path'):
                x,y,sx,sy=map(float,re.findall(r'-?[0-9.]+',path.get('transform')))
                parse_path(path.get('d'),TransformPen(bounds,(sx,0,0,sy,x,y+row)))
            l,b,r,t=bounds.bounds
            assert 0<l<r<1000 and 135<b<t<400 and b>prev,(g.get('aria-label'),bounds.bounds,prev)
            prev=t
            for x,y,u,v in boxes:
                assert r<x or l>u or t<y or b>v,(g.get('aria-label'),bounds.bounds,(x,y,u,v))
            boxes.append(bounds.bounds)
    assert len(boxes)==54


def banners():
    for name in ['build/docs/banner.svg','build/docs/Specification.html']:
        text=Path(name).read_text()
        if name.endswith('html'):
            text=text.split('<header>',1)[1].split('</header>',1)[0]
        start=text.index('<svg ')
        cells(text[start:text.index('</svg>',start)+6])
        for script,c in [('hebrew','ש'),('thai','ก'),('ethiopic','ሀ'),('georgian','ა'),('cherokee','Ꭰ'),('devanagari','क'),('bengali','ক'),('sinhala','ක'),('telugu','క'),('arabic','م'),('tamil','அ')]:
            import uharfbuzz as hb
            from fontTools.pens.svgPathPen import SVGPathPen
            for path in sorted(Path("build/opentype").glob("NovaKingstonSans*-Regular.otf")):
                face=hb.Font(hb.Face(path.read_bytes()))
                gid=face.get_nominal_glyph(ord(c))
                if gid:
                    pen=SVGPathPen(None)
                    face.draw_glyph_with_pen(gid,pen)
                    d=pen.getCommands()
                    break
            else:
                raise AssertionError((script,c,"missing compiled glyph"))
            tag=text.split(' d="'+d+'"')[0]
            assert len(tag)<len(text), (name,c)
            sx,sy=map(float, re.findall(r'scale\(([^)]+)\)',tag)[-1].split())
            assert sx==-sy and 0<sx<=.027, (name,c,sx)

if __name__=='__main__':
    for style in ['Bold','SemiBold']:
        font=TTFont('build/core/opentype/NovaKingstonSans-'+style+'.otf')
        for code,sheet in [(118,'Latin'),(0xff56,'Latin-Extended')]:
            g=ET.parse(Path('source')/style/(sheet+'.svg')).find(f'.//*[@id="glyph-{code:04X}"]')
            a,b=RecordingPen(),RecordingPen()
            parse_path(g[0].get('d'),a)
            font.getGlyphSet()[font.getBestCmap()[code]].draw(b)
            for pen in (a,b):
                check_v(pen.value)
    banners()
