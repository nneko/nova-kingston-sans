"""Locate extended-family findings on specific closed contours.

Retain all detector emissions. A structural description is not an approval.
"""
import math
from collections import defaultdict
from geometry_evidence import describe, tangent_angles
from joins import scan as joins
from dimples import scan as dimples
from pinches import scan as pinches


def contours(commands):
    part = []
    for op, pts in commands:
        if (op == 'moveTo') != (not part) or op not in ('moveTo','lineTo','curveTo','closePath'):
            raise ValueError(('invalid contour sequence', op))
        if not all(math.isfinite(v) for p in pts for v in p):
            raise ValueError('nonfinite outline')
        part.append((op, pts))
        if op == 'closePath':
            yield part
            part = []
    if part:
        raise ValueError('unterminated contour')


def segments(part):
    start = last = complex(*part[0][1][0])
    for op, pts in part[1:]:
        edge = (last, start) if op == 'closePath' else (last, *(complex(*p) for p in pts))
        if edge[0] != edge[-1] or len(edge) > 2:
            yield edge
        last = edge[-1]


def invalid(edges, *, compiled=False):
    if not edges:
        return 'empty contour'
    if len(edges) == 2 and edges[0] == edges[1][::-1]:
        return 'retraced contour'
    for i, a in enumerate(edges):
        # HarfBuzz may append a sub-.001 closure line because of CFF
        # accumulation. Test exact source retraces separately before projection.
        if a == edges[i-1][::-1] and (not compiled or abs(a[-1]-a[0]) >= .001):
            return 'retraced segment'
    return ''


def monotone_s(left, right):
    """Prove a single smooth change of bend, with no coordinate reversal.

    Derivative coefficients must be forward in both axes. Require handles
    to agree at the junction and each cubic control polygon to turn in a
    single direction. A small discontinuity is not an exact tangent.
    """
    if len(left) != 4 or len(right) != 4:
        return False
    def cross(u, v):
        return (u.conjugate()*v).imag
    u, v = left[3]-left[2], right[1]-right[0]
    if cross(u,v) or (u.conjugate()*v).real <= 0:
        return False
    bends = []
    chord = right[-1]-left[0]
    for arc in (left,right):
        a,b,c = [y-x for x,y in zip(arc,arc[1:])]
        for z in (a,b,c):
            if (not z or z.real*chord.real < 0 or z.imag*chord.imag < 0
                    or (chord.real == 0 and z.real) or (chord.imag == 0 and z.imag)):
                return False
            if (z.conjugate()*chord).real <= 0:
                return False
        signs = cross(a,b),cross(a,c),cross(b,c)
        if min(signs) < 0 < max(signs):
            return False
        bends.append(sum(signs))
    return bends[0]*bends[1] < 0


def findings(commands):
    """Return the same per-detector order as the original whole-glyph scan."""
    groups = [[], [], []]
    for ci, part in enumerate(contours(commands)):
        raw = list(segments(part))
        problem = invalid(raw, compiled=True)
        if problem:
            raise ValueError((ci,problem))
        hits = list(joins(part))
        tips = list(pinches(part))
        turns = list(dimples(part))
        if not (hits or tips or turns):
            continue
        edges = [e for e in raw if abs(e[0]-e[-1]) > .001]
        points = defaultdict(list)
        for j,e in enumerate(edges):
            points[e[-1].real,e[-1].imag].append(j)
        angles = tangent_angles(part) if hits else {}
        for kind,pt in hits:
            angle,reason = describe(kind,pt,angles)
            indexes = points[tuple(pt)]
            if len(indexes)>1:
                # Replay only each candidate edge pair, so a coordinate
                # shared with a corner cannot mask the emitting join.
                matches=[]
                for index in indexes:
                    a,b = edges[index], edges[(index+1)%len(edges)]
                    xy=lambda z:(z.real,z.imag)
                    pair=[('moveTo',(xy(a[0]),))]
                    for e in (a,b):
                        pair.append(('curveTo' if len(e)==4 else 'lineTo',tuple(map(xy,e[1:]))))
                    pair.append(('closePath',()))
                    if (kind,pt) in joins(pair):
                        matches.append(index)
                        angle,reason=describe(kind,pt,tangent_angles(pair))
                if len(matches)==1:
                    indexes=matches
            category = {'jump':'curvature mismatch','reverse':'bend with tangent change',
                        'kink':'shallow corner'}[kind]
            if len(indexes)!=1 or angle=='':
                category='ambiguous within contour'
            elif kind=='reverse':
                j=indexes[0]
                if angle == 0 and monotone_s(edges[j],edges[(j+1)%len(edges)]):
                    category='exact monotone S'
                elif angle < .001:
                    category='near-tangent reversal'
            groups[0].append((kind,pt,kind,pt,angle,reason,ci,','.join(map(str,indexes)),category))
        for pt in tips:
            indexes=[j for j,e in enumerate(edges) if (round(e[0].real,2),round(e[0].imag,2))==tuple(pt[:2])]
            groups[1].append(('pinch',pt,'pinch',pt,'','Inspect narrow opening against adjacent flanks',
                              ci,','.join(map(str,indexes)),'acute narrowing'))
        for j,k in turns:
            if isinstance(k,str):
                category = {'inflection':'internal bend change','double-overshoot':'terminal overshoot'}[k]
            else:
                category = 'reverse tangent turn'
            groups[2].append(('dimple',(j,k),k if isinstance(k,str) else 'turn',j,
                              '' if isinstance(k,str) else k,'Inspect local reverse turn or internal extremum',
                              ci,str(j),category))
    groups[0].sort(key=lambda row: row[0]=='kink')
    for group in groups:
        yield from group
