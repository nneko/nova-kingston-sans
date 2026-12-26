"""Check shallow reverse turns at rounded joins, including the closing seam."""
from pathlib import Path
import math
import hashlib
import csv
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen


STYLES = ('Regular','SemiBold','Bold','Italic','Monospace')


from design_rules import design_units
def cross(a,b):
    return a.real*b.imag-a.imag*b.real


def inspect(edges):
    for i, left in enumerate(edges):
        right = edges[(i+1)%len(edges)]
        if len(left)==len(right)==2:
            continue
        point = left[-1]
        u,v = point-left[-2],right[1]-point
        turn = cross(u,v)
        if abs(turn)<.001*abs(u)*abs(v) or turn==0:
            continue
        dot = (u.conjugate()*v).real
        if dot<=0 or abs(turn)>.46631*dot:
            continue
        # The tangent jumps against the local bending direction. A line
        # contributes no turn. Ignore ordinary smooth inflections.
        a = cross(left[-2]-left[-3],u) if len(left)==4 else 0
        b = cross(v,right[2]-right[1]) if len(right)==4 else 0
        if a*turn<=0 and b*turn<=0 and (a or b):
            yield i,round(math.degrees(math.atan2(abs(turn),dot)),3)


def scan(commands):
    for op,pts in commands:
        if op=='moveTo':
            edges=[]
            start=last=complex(*pts[0])
            continue
        edge=(last,start) if op=='closePath' else (last,*(complex(*p) for p in pts))
        if abs(last-edge[-1])>.001:
            edges.append(edge)
        last=edge[-1]
        if op=='closePath':
            yield from inspect(edges)
            for i in caps(edges):
                yield i,'double-overshoot'
            # A sign change in the curvature numerator detects a bump
            # inside a cubic even if its endpoint tangents are smooth.
            for i,edge in enumerate(edges):
                if len(edge)!=4:
                    continue
                p,a,b,q=edge
                u,v,w=a-p,b-a,q-b
                first,final=cross(u,v),cross(v,w)
                middle=cross(u,w)
                if first*final<0 or (first*middle<0 and final*middle<0 and middle*middle>4*first*final):
                    yield i,'inflection'


def controls():
    for rot in (1,1j,-1,-1j):
        for dip in (0,.25,6):
            edges=[(0,100),(100,160-dip*1j,200+40j,200+100j),
                   (200+100j,200+160j,160+200j,100+200j),(100+200j,200j)]
            edges=[tuple(rot*z for z in edge) for edge in edges]
            for chain in (edges,[e[::-1] for e in edges[::-1]]):
                assert bool(list(inspect(chain)))==bool(dip)


def caps(edges):
    for i,a in enumerate(edges):
        if len(a)!=2 or len(edges)<4:continue
        b,c,d=(edges[(i+j)%len(edges)] for j in (1,2,3))
        if len(b)!=4 or len(c)!=4 or len(d)!=2:continue
        u=a[1]-a[0];v=d[1]-d[0];width=c[-1]-b[0]
        if min(abs(u),abs(v))<25 or abs(width)<30:continue
        if abs(u/abs(u)+v/abs(v))>.01:continue
        middle=b[-1]-(b[0]+c[-1])/2
        if abs((middle/u).imag)>.05*abs(middle/u) or not .35<abs(middle/width)<.68:continue
        if abs((width/u).real)>.3*abs(width/u):continue
        # Normalize to the axes of the cap (also works for sheared or rotated outlines).
        def project(z):
            return complex(cross(z,width)/cross(middle,width),cross(middle,z)/cross(middle,width))
        p,q,r,t=[project(z-b[0]) for z in (b[1],b[2],c[1],c[2])]
        if min(-p.imag,t.imag-1,q.real-1,r.real-1)>.002:
            yield i


def cap_controls():
    for rotate in (1, -1, 1j, -1j):
        for skew in (0,.176327):
            for dip in (0,1,6,24):
                def point(z):
                    return (z+skew*z.imag)*rotate
                curves=[(0,100),(100,160-dip*1j,200+dip+40j,200+100j),
                        (200+100j,200+dip+160j,160+(200+dip)*1j,100+200j),
                        (100+200j,200j)]
                edges=[tuple(map(point,c)) for c in curves]
                for shift in range(4):
                    chain=edges[shift:]+edges[:shift]
                    assert bool(list(caps(chain)))==bool(dip)
                    assert bool(list(caps([c[::-1] for c in chain[::-1]])))==bool(dip)
    # Isolated hollow in an otherwise smooth curve and the convex control.
    for h in (-10,10):
        v=[('moveTo',((0,0),)),('curveTo',((20,h),(80,10),(100,0))),('closePath',())]
        assert any(kind=='inflection'for _,kind in scan(v))==(h<0)


def probe(commands):
    # Append a damaged rounded terminal to a copy of a real glyph in memory.
    # The corresponding clean terminal must leave the original results intact.
    original=list(scan(commands))
    for error in (0,6):
        extra=[('moveTo',((0,0),)),('lineTo',((100,0),)),
               ('curveTo',((160,-error),(200+error,40),(200,100))),
               ('curveTo',((200+error,160),(160,200+error),(100,200))),
               ('lineTo',((0,200),)),('closePath',())]
        result=list(scan(commands+extra))
        if error:
            assert result.count((0,'double-overshoot'))==original.count((0,'double-overshoot'))+1
        else:
            assert result==original


def audit(root,report):
    controls()
    cap_controls()
    with open('tests/manifest.csv') as inp:
        groups={int(row['Unicode'][2:],16):row['Batch'] for row in csv.DictReader(inp)}
    assert len(groups)==46491 and len(set(groups.values()))==99
    coverage=[]
    summary=[]
    failures=[]
    with report.open('w') as out:
        out.write('Style,Code,Edge,IndicatorOrReverseDegrees\n')
        for style in STYLES:
            f=hb.Font(hb.Face((root/f'NovaKingstonSans-{style}.otf').read_bytes()))
            assert set(f.face.unicodes)==set(groups)
            hashes={key:hashlib.sha256() for key in set(groups.values())}
            counts={k:0 for k in hashes}
            probes={}
            defects={k:0 for k in hashes}
            for cp in sorted(groups):
                pen=RecordingPen()
                f.draw_glyph_with_pen(f.get_nominal_glyph(cp),pen)
                group=groups[cp]
                if group not in probes:
                    probe(pen.value)
                    probes[group]=cp
                counts[group]+=1
                for edge,kind in scan(design_units(pen.value,style,cp)):
                    line=f'{style},U+{cp:04X},{edge},{kind}\n'
                    out.write(line)
                    hashes[groups[cp]].update(line.encode())
                    if kind=='double-overshoot':
                        defects[group]+=1
                        failures.append(line)
            assert set(probes)==set(hashes) and min(counts.values())>0 and sum(counts.values())==46491
            coverage.extend((style,k,counts[k],f'U+{probes[k]:04X}',1,1,defects[k]) for k in sorted(hashes))
            summary.extend(f'{style},{key},{digest.hexdigest()}\n' for key,digest in sorted(hashes.items()))
            print(style,len(groups),flush=True)
    assert len(coverage)==495
    with report.with_name('dimple-coverage.csv').open('w',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['Style','Set','CodePoints','ProbeHost','CleanControlAccepted','DamagedControlRejected','DoubleOvershoots'])
        writer.writerows(coverage)
    return ''.join(summary),failures


if __name__=='__main__':
    output=Path('build/validation')
    output.mkdir(parents=True,exist_ok=True)
    summary,failures=audit(Path('build/core/opentype'),output/'dimples.csv')
    (output/'dimples.sha256').write_text(summary)
    assert not failures,(len(failures),failures[:10])
    # Some inflections and abrupt turns are designed features. Report any
    # change to those separately from the unconditional terminal rule.
    from indicator_limits import check_curves
    check_curves(output/'dimples.csv',summary)
