"""Inventory potential contour defects in every encoded glyph. Corners can be intentional."""
import csv
import math
import sys
from pathlib import Path
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from axis import curvatures


from design_rules import design_units
def scan(commands):
    for kind, point, _, _ in curvatures(commands):
        yield kind, point
    for op, pts in commands:
        if op == "moveTo":
            start = last = pts[0]
            edges = []
            continue
        if op == "closePath":
            pts = (start,)
        end = pts[-1]
        if math.dist(last, end) > .01:
            edges.append((last, *pts))
        last = end
        if op != "closePath":
            continue
        for a, b in zip(edges, edges[1:]+edges[:1]):
            x, y = a[-1]
            if len(a) == len(b) == 2:
                continue
            if min(math.dist(a[0],a[-1]), math.dist(b[0],b[-1])) < 70:
                continue
            u, v = x-a[-2][0], y-a[-2][1]
            r, s = b[1][0]-x, b[1][1]-y
            if min(u*u+v*v,r*r+s*s) < 100:
                continue
            # Large angles are typically designed corners. Flag the nearly smooth ones.
            dot = u*r+v*s
            if dot > 0 and .07*dot < abs(u*s-v*r) < .36*dot:
                yield 'kink', (x,y)


def audit(root):
    with open('tests/manifest.csv') as file:
        sheets = {int(r['Unicode'][2:],16):r['Batch'] for r in csv.DictReader(file)}
    assert len(sheets) == 46491 and len(set(sheets.values())) == 99
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        font = hb.Font(hb.Face((root/f'NovaKingstonSans-{style}.otf').read_bytes()))
        for code, sheet in sorted(sheets.items()):
            pen = RecordingPen()
            gid = font.get_nominal_glyph(code)
            assert gid is not None
            font.draw_glyph_with_pen(gid,pen)
            for kind,(x,y) in scan(design_units(pen.value,style,code)):
                if kind=='reverse' and style in ('SemiBold','Bold') and chr(code) in 'KĶǨƘＫ':
                    from capital_curves import round_tip
                    if round_tip(design_units(pen.value,style,code),(x,y),style):
                        continue
                yield style,sheet,f'U+{code:04X}',kind,round(x,1),round(y,1)
        print(style,len(sheets),'join scans',flush=True)


if __name__ == '__main__':
    out = Path(sys.argv[2]) if len(sys.argv)>2 else Path('build/validation/joins.csv')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Style','Sheet','Code','Indicator','X','Y'])
        writer.writerows(audit(Path(sys.argv[1]) if len(sys.argv)>1 else Path('build/core/opentype')))
    if len(sys.argv)==1:
        from indicator_limits import compare_inventory
        compare_inventory(out)
