"""Verify the actual CFF curves, including detached accents and fullwidth letters."""
import design_metrics as metrics
from pathlib import Path
from math import hypot
from fontTools.pens.recordingPen import RecordingPen
from fontTools.misc.bezierTools import cubicPointAtT
import uharfbuzz as hb


def outline(font, char, style):
    gid = font.get_nominal_glyph(ord(char))
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    factor = metrics.STYLES[style].scale
    from fontTools.pens.boundsPen import BoundsPen
    bounds=BoundsPen(None)
    # Detached marks can overhang the bowl, especially italic o with tilde.
    for op, pts in pen.value:
        getattr(bounds,op)(*pts)
        if op == "closePath":
            break
    center=(bounds.bounds[0]+bounds.bounds[2])/2
    return [(op,tuple((x/factor,y/factor) for x,y in pts)) for op,pts in pen.value], center/factor


def check_circle(commands, center, inner):
    radii = [510, inner]
    loop = -1
    worst = 0
    for op, pts in commands:
        if op == 'moveTo':
            loop += 1
            start = prev = pts[0]
            sweep = 0
        elif op == 'curveTo':
            for i in range(65):
                x,y = cubicPointAtT(prev, *pts, i/64)
                worst = max(worst, abs(hypot(x-center, y-510)-radii[loop]))
            end = pts[-1]
            sweep += (prev[0]-center)*(end[1]-510)-(prev[1]-510)*(end[0]-center)
            prev = end
        elif op == 'closePath':
            assert hypot(prev[0]-start[0],prev[1]-start[1]) < .001
            assert sweep < 0 if loop == 0 else sweep > 0
        else:
            raise ValueError('Non-cubic segment in o')
    assert loop == 1 and worst < .001, worst
    return worst


def run(style, inner):
    font = hb.Font(hb.Face(Path('build/core/opentype/NovaKingstonSans-'+style+'.otf').read_bytes()))
    for c,variants in [('o','òóôõöōŏőǒȍȏȫȭȯȱṍṏṑṓọỏốồổỗộｏ'),
                       ('g','ĝğġģǧǵḡｇ'),('h','ĥȟḥḫｈ'),('z','źżžẓｚ')]:
        v,x = outline(font,c,style)
        for a in variants:
            w,y = outline(font,a,style)
            assert len(w)>=len(v)
            for (op,p),(op2,q) in zip(v,w):
                assert op==op2 and len(p)==len(q),(style,a)
                for (u,t),(m,n) in zip(p,q):
                    assert max(abs((u-x)-(m-y)),abs(t-n)) < .01, (style,a)
        if c=='o':
            worst=check_circle(v,x,inner)
        if c=='z':
            diagonals=[]
            for i,(op,p) in enumerate(v):
                if op=='lineTo':
                    a,b=v[i-1][1][-1]
                    dx,dy=p[-1][0]-a,p[-1][1]-b
                    if abs(dy)>.01:
                        assert abs(dy)>450
                        diagonals.append(dx/dy)
            assert len(diagonals)==2 and abs(diagonals[0]-diagonals[1])<.00001
        if c in 'gh':
            for i in ([12,19] if c=='g' else [6]):
                assert v[i][0]=='curveTo'
                points=[v[i-1][1][-1],*v[i][1]]
                turns=[]
                for a,b,d in zip(points,points[1:],points[2:]):
                    turns.append((b[0]-a[0])*(d[1]-b[1])-(b[1]-a[1])*(d[0]-b[0]))
                assert turns[0]*turns[1]>0,(style,c,turns)
    print(style, 'maximum sampled radial error', worst)


if __name__=='__main__':
    run('SemiBold',292)
    run('Bold',266)
    for style in ('Regular','Italic','Monospace'):
        font = hb.Font(hb.Face(Path('build/core/opentype/NovaKingstonSans-'+style+'.otf').read_bytes()))
        for c in 'oòóôõöōŏőǒȍȏȫȭȯȱṍṏṑṓọỏốồổỗộｏ':
            v,x = outline(font,c,style)
            ends=[i for i,(op,_) in enumerate(v) if op=='closePath']
            assert len(ends)>=2
            check_circle(v[:ends[1]+1],x,318.81943 if style=='Monospace' else 338)
        print(style, 'circular o and 27 derivatives verified')
