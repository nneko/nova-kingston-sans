"""Check upright heavy weights against corresponding straight Regular segments."""
from pathlib import Path
from xml.etree import ElementTree as ET
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path
import csv
import sys
import unicodedata
import uharfbuzz as hb


import math

def curve_checks(c,v):
    base=unicodedata.normalize('NFKD',c)[0]
    if base not in ('G','Q') or c not in 'GĜĞĠĢǦǴḠＧQＱ':return []
    first=[]
    for op,pts in v:
        if op=='closePath':break
        first.append((op,pts))
    if base=='Q':
        x,y=first[0][1][0]
        C,D,_=first[1][1]
        A,B,_=next(pts for op,pts in reversed(first) if op=='curveTo')
        center=next(pts[-1][1] for op,pts in first if pts and pts[-1][0]==min(p[-1][0] for k,p in first if p))
        if abs(y-center)>.02:return ['off-center bowl']
        if max(abs(x-B[0]),abs(x-C[0]))>.02:return ['lost tangent']
        k=(x-A[0])/(B[1]-y)**2
        h=(x-D[0])/(y-C[1])**2
        if min(k,h)<=0 or max(h,k)>1.05*min(h,k):return ['curvature discontinuity']
    else:
        # The underside should descend to a single minimum, then ascend.
        x,y=first[0][1][0]
        low=[p[1] for op,pts in first for p in pts if abs(p[0]-x)<320 and p[1]<100]
        if min(low)<y-.02:return ['lower bowl reversal']
    return []

import math
def curvatures(commands):
    def diff(a,b):return a[0]-b[0],a[1]-b[1]
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    def dot(a,b):return a[0]*b[0]+a[1]*b[1]
    for op,pts in commands:
        if op=='moveTo':
            start=prev=pts[0];curves=[]
        elif op=='closePath':
            if math.dist(prev,start)<.01 and curves:curves.append(curves[0])
            for a,b in zip(curves,curves[1:]):
                if not a or not b:continue
                P,A,B,C=a;_,D,E,F=b
                u=diff(C,B);v=diff(D,C)
                m,n=math.hypot(*u),math.hypot(*v)
                if min(m,n)<25 or dot(u,v)<=0:continue
                angle=abs(cross(u,v))/(m*n)
                if angle>.06:continue
                k=cross(u,diff(A,C))/m**3
                l=cross(v,diff(E,C))/n**3
                long=min(math.dist(P,C),math.dist(C,F))
                if long>=240 and max(abs(k),abs(l))>.0006 and min(abs(k),abs(l))*2.4<max(abs(k),abs(l)):
                    yield 'jump',C,k,l
                if long>=65 and k*l<0 and abs(k-l)>.00065:
                    yield 'reverse',C,k,l
        else:
            if op=='curveTo':curves.append((prev,*pts))
            elif math.dist(prev,pts[-1])>.01:curves.append(None)
            prev=pts[-1]

def lines(v):
    for i,(op,pts) in enumerate(v):
        if op=='moveTo':
            start=prev=pts[0]
        elif op in ('lineTo','closePath'):
            end=start if op=='closePath' else pts[0]
            if end!=prev:
                yield i,prev,end
            prev=end
        else:
            prev=pts[-1]


def candidates(c,v,r):
    # Corresponding edges must have the same direction and nearby endpoints.
    refs=list(lines(r))
    base=unicodedata.normalize('NFKD',c)[0]
    for i,u,w in lines(v):
        dx,dy=abs(u[0]-w[0]),abs(u[1]-w[1])
        j=int(dx>dy)
        length=max(dx,dy)
        if length<55 or min(dx,dy)<.05 or min(dx,dy)>.45*length:
            continue
        limit=min(118,.48*length+20)
        near=[]
        for _,x,y in refs:
            if abs(x[0]-u[0])>limit or abs(x[1]-u[1])>limit:
                continue
            err=max(abs(x[0]-u[0]),abs(x[1]-u[1]),abs(y[0]-w[0]),abs(y[1]-w[1]))
            if err<=limit:
                near.append((err,x,y))
        if not near:
            continue
        err,x,y=min(near)
        # The two inner joins in Regular a have a small optical taper.
        tolerance=6 if base=='a' and not j else 2.01
        if abs(x[j]-y[j])<=tolerance and abs(x[1-j]-y[1-j])>55:
            yield i,j


def source(folder):
    for file in sorted(folder.glob('*.svg')):
        for g in ET.parse(file).iter():
            if g.get('id','').startswith('glyph-'):
                yield int(g.get('id')[6:],16),file.stem,g[0].get('d') if len(g) else ''


def main():
    with open('tests/manifest.csv') as f:
        codes={int(row['Unicode'][2:],16):row['Batch'] for row in csv.DictReader(f)}
    if len(codes)!=46491 or len(set(codes.values()))!=99:
        raise ValueError('Unexpected coverage')
    styles=('Regular','SemiBold','Bold')
    fonts=[hb.Font(hb.Face(Path('build/core/opentype/NovaKingstonSans-'+s+'.otf').read_bytes())) for s in styles]
    with open('tests/fixtures/curve-joins.csv') as f:
        limits={(r['Style'],int(r['Codepoint'])):int(r['PriorBroadJoins']) for r in csv.DictReader(f)}
    seen=set()
    failures=[]
    for group in zip(*(source(Path('source')/s) for s in styles)):
        cp,sheet,_=group[0]
        assert cp not in seen and all((c,b)==(cp,codes[cp]) for c,b,_ in group)
        seen.add(cp)
        for compiled in (False,True):
            commands=[]
            for (_,_,d),font in zip(group,fonts):
                pen=RecordingPen()
                if compiled:
                    gid=font.get_nominal_glyph(cp)
                    assert gid is not None
                    font.draw_glyph_with_pen(gid,pen)
                elif d:
                    parse_path(d,pen)
                from design_rules import design_units
                commands.append(design_units(pen.value,styles[len(commands)],cp))
            for style,v in zip(styles[1:],commands[1:]):
                for issue in curve_checks(chr(cp),v):
                    failures.append((style,sheet,f'U+{cp:04X}','CFF' if compiled else 'SVG',issue))
                if compiled:
                    # A reversal alone may be an intentional inflection, e.g. S.
                    jumps=[pt for kind,pt,k,l in curvatures(v) if kind=='jump']
                    if len(jumps)>limits.get((style,cp),0):
                        failures.append((style,sheet,f'U+{cp:04X}','new broad curvature jump',jumps))
                for i,j in candidates(chr(cp),v,commands[0]):
                    failures.append((style,sheet,f'U+{cp:04X}','CFF' if compiled else 'SVG',i,'horizontal' if j else 'vertical'))
    assert seen==codes.keys()
    print('99 sets,',len(seen),'characters per weight, SVG and CFF,',len(failures),'axis or curvature failures',flush=True)
    if failures:
        for row in failures:print(*row)
        sys.exit(1)


if __name__=='__main__':
    main()
