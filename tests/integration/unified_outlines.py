"""Reject double ink and contour changes under nonzero winding union."""
import pathops
from fontTools.svgLib.path import parse_path

def check(p):
    if not p or not p.area:
        return 'empty'
    before=len(list(p.contours))
    # Compare nonzero ink to parity fill to expose doubled strokes, even
    # when nested rings or an unrelated counter balance signed areas.
    even=pathops.Path()
    even.addPath(p)
    even.fillType=pathops.FillType.EVEN_ODD
    merged=pathops.simplify(p)
    if len(list(merged.contours))!=before:
        return 'contour change'
    if abs(abs(p.area)-abs(merged.area))>.01:
        # Skia may reduce cubic segments to quadratics during union.
        # Require identical filled regions and a stable second union.
        if (pathops.PathVerb.QUAD not in merged.verbs
                or pathops.PathVerb.QUAD in p.verbs
                or pathops.op(p,merged,pathops.PathOp.XOR).area != 0
                or abs(merged.area-pathops.simplify(merged).area)>.01):
            return 'area change'
    if abs(pathops.op(merged,even,pathops.PathOp.XOR).area)>.01:
        return 'overlap'
    return 'clear'

def controls():
    for d,valid in [
        ('M0 0H100V100H0Z',True),
        ('M0 0H100V100H0ZM20 20V80H80V20Z',True),
        ('M0 0H100V100H0ZM110 0H160V60H110Z',True),
        ('M0 0H100V100H0ZM20 20H80V80H20Z',False),
        ('M0 0H100V100H0ZM90 0H160V60H90Z',False),
        ('M0 0H100V100H0ZM100 0H160V60H100Z',False),
        ('M0 0L100 100H0L100 0Z',False)]:
        p=pathops.Path();parse_path(d,p.getPen())
        assert (check(p)=='clear')==valid,d
if __name__=='__main__':
    controls()
