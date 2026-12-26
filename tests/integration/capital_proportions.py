"""Measure the E/F arms, K flanks and shared P/R bowl in all five outputs."""
import design_metrics as dm
import math
import json
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform
from fontTools.misc.bezierTools import curveLineIntersections
from design_rules import pieces, STYLES

def section(commands, y):
    hits=[]
    for contour in pieces(commands):
        start=prev=contour[0][1][0]
        for op,pts in contour[1:]:
            end=pts[-1] if pts else start
            if op=='curveTo':
                hits.extend(p.pt[0] for p in curveLineIntersections((prev,*pts),[(-500,y),(4000,y)]))
            elif min(prev[1],end[1])<=y<max(prev[1],end[1]):
                hits.append(prev[0]+(end[0]-prev[0])*(y-prev[1])/(end[1]-prev[1]))
            prev=end
    return sorted(hits)

def check(st):
    with TTFont(Path('build/core/opentype',f'NovaKingstonSans-{st}.otf')) as font:
        gs=font.getGlyphSet()
        cm=font.getBestCmap()
        def outline(c):
            p=RecordingPen()
            slant=math.tan(math.radians(10)) if st=='Italic' else 0
            gs[cm[ord(c)]].draw(TransformPen(p,Transform(1,0,-slant,1,0,0)))
            factor = dm.STYLES[st].inherited
            return [(op,tuple((x/factor,y/factor) for x,y in pts)) for op,pts in p.value]
        if st=='Monospace':
            from design_rules import check_mono,mono_masters
            checked=[c for c in mono_masters() if c.isupper()]
            check_mono(font,checked)
            for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
                from design_rules import bounds
                assert abs(bounds(outline(c))[3]*dm.LEGACY_MONO-dm.STYLES['Monospace'].cap)<1,c
            assert len(checked)>=52
            print(st,len(checked),'capital outlines verified against the fixed grid')
            return
        # Five compact, tangent turns: two beneath the bar, two above and the apex.
        for letter in 'AÀÁÂÃÄÅĀĂĄǍǞǠǺȀȂȦẠẢẤẦẨẪẬẮẰẲẴẶÅＡ':
            edges=[]
            for op,pts in outline(letter):
                if op=='moveTo':
                    last=pts[0]
                elif op in ('lineTo','curveTo'):
                    edges.append((last,*pts))
                    last=pts[-1]
            turns=[]
            for j,e in enumerate(edges):
                if len(e)!=4 or not 260<e[0][1]<1300 or not 260<e[-1][1]<1300:
                    continue
                chord=math.dist(e[0],e[-1])
                if chord>150:continue
                turns.append(chord)
                before=edges[j-1]
                after=next(q for q in edges if math.dist(q[0],e[-1])<.01)
                for first,second in ((before,e),(e,after)):
                    u=complex(*first[-1])-complex(*first[-2])
                    v=complex(*second[1])-complex(*second[0])
                    assert abs(u)*abs(v)>0 and (u.conjugate()*v).real>.9999*abs(u)*abs(v),(st,letter,'corner tangent')
            assert len(turns)==5 and min(turns)>4 and max(turns)<26,(st,letter,turns)
        for c in 'EF':
            a=outline(c)
            stem=section(a,1050)[1]
            ratio=(section(a,741)[-1]-stem)/(section(a,1378)[-1]-stem)
            assert .81<ratio<.89,(st,c,ratio)
        p,r=map(outline,'PR')
        assert pieces(p)[1]==pieces(r)[1],st
        # The exit below the bowl closes into the stem where R has its leg.
        for y in (1000,1150,1310,1420):
            u,v=section(p,y),section(r,y)
            assert len(u)==len(v) and max(abs(x-z) for x,z in zip(u,v))<.01,(st,y)
        assert len(section(p,210))==2 and len(section(r,210))==4
        from capital_curves import check as check_curves
        check_curves(font,st)
        k=outline('K')
        for y in (308,1112):
            a=section(k,y)
            assert len(a)==4,(st,y,a)
            normal=(a[3]-a[2]) / math.hypot(1,(section(k,y+5)[-1]-section(k,y-5)[-1])/10)
            assert .8 < normal/(a[1]-a[0]) < 1.2,(st,y,normal,a)
        arms=json.loads(Path('tests/fixtures/capital-arms.json').read_text())
        tested=0
        for key,(length,cut,y) in arms.items():
            style,c=key.split('/')
            if style!=st:
                continue
            prev=None
            found=False
            for op,pts in outline(c):
                if op=='lineTo' and abs(pts[0][1]-y)<.01 and abs(prev[1]-y)<.01:
                    if abs(pts[0][0]-prev[0]-(length-cut))<.01:
                        found=True
                if pts:
                    prev=pts[-1]
            assert found and 0<cut<length,(key,length,cut)
            tested+=1
        assert tested==43
        print(st,'capital proportions and accented forms checked')
for style in STYLES:
    check(style)
