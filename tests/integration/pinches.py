"""Detect local narrowing at acute contour joins, independent of script and rotation."""
import math
from pathlib import Path
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen


from design_rules import design_units
def angle(a, b):
    return math.degrees(math.atan2(abs(a.real*b.imag-a.imag*b.real),
                                   a.real*b.real+a.imag*b.imag))


def midway(edge):
    if len(edge) == 2:
        return (edge[0]+edge[1])/2
    a,b,c,d = edge
    return (a+3*b+3*c+d)/8


def inspect(edges):
    # Compare the opening within a short join with the next pair of flanks.
    # Include the closing edge and both winding directions.
    for i, right in enumerate(edges):
        left = edges[i-1]
        apex = right[0]
        a,b = left[0]-apex,right[-1]-apex
        if max(abs(a),abs(b)) > 110 or angle(a,b) >= 80:
            continue
        near = midway(left)-apex, midway(right)-apex
        far = midway(edges[i-2])-apex, midway(edges[(i+1)%len(edges)])-apex
        if min(map(abs,far)) < 45:
            continue
        tangent = left[-2]-apex,right[1]-apex
        if min(map(abs,tangent)) > .01 and angle(*tangent) < angle(*near):
            near = tangent
        opening, flank = angle(*near), angle(*far)
        if (opening < 65 and flank < 105 and flank-opening > 9
                and all(3 < angle(x,y) < 40 for x,y in zip(near,far))):
            yield (round(apex.real,2),round(apex.imag,2),round(opening,2),round(flank,2))


def scan(commands):
    for op,points in commands:
        if op == 'moveTo':
            first = last = complex(*points[0])
            edges = []
            continue
        edge = (last,first) if op == 'closePath' else (last, *(complex(*p) for p in points))
        if abs(last-edge[-1]) > .01:
            edges.append(edge)
        last = edge[-1]
        if op == 'closePath' and len(edges) >= 4:
            yield from inspect(edges)


def controls():
    for rotation in (1,1j,-1,-1j):
        for width, expected in ((5,True),(20,False)):
            pts = [rotation*z for z in (-80+200j,-width+50j,0,width+50j,80+200j)]
            for chain in (pts,pts[::-1]):
                assert bool(list(inspect(list(zip(chain,chain[1:]))))) == expected


if __name__ == '__main__':
    controls()
    out = Path('build/validation/pinches.csv')
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open('w') as report:
        report.write('Style,Code,X,Y,NearDegrees,FarDegrees\n')
        for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
            font = hb.Font(hb.Face(Path(f'build/core/opentype/NovaKingstonSans-{style}.otf').read_bytes()))
            codes = sorted(font.face.unicodes)
            assert len(codes) == 46491
            for cp in codes:
                pen = RecordingPen()
                font.draw_glyph_with_pen(font.get_nominal_glyph(cp),pen)
                for row in scan(design_units(pen.value,style,cp)):
                    report.write(f'{style},U+{cp:04X},'+','.join(map(str,row))+'\n')
            print(style,len(codes),flush=True)
    from indicator_limits import compare_inventory
    compare_inventory(out)
