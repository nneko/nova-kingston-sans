"""Local certificates for cubic geometry. No sampling or rendering."""
from fractions import Fraction

def cross(a,b):
    return a.real*b.imag-a.imag*b.real

def loop(edge):
    """Two distinct interior parameters give the same point on a cubic."""
    p,q,r,s=edge
    if ((p.real<=q.real<=r.real<=s.real or p.real>=q.real>=r.real>=s.real)
            and p.real!=s.real):
        return False
    if (p.imag<=q.imag<=r.imag<=s.imag or p.imag>=q.imag>=r.imag>=s.imag) and p.imag!=s.imag:
        return False
    a=s-3*r+3*q-p
    b=3*(r-2*q+p)
    c=3*(q-p)
    d=cross(a,b)
    if not d:
        return False
    u=cross(c,a)/d
    v=u*u-cross(b,c)/d
    if not (0<u<2 and v>0 and 1-u+v>0 and u*u>4*v):
        return False
    # Confirm candidates exactly to exclude endpoint coincidences.
    def coeff(values):
        x,y,z,w=map(Fraction,values)
        return w-3*z+3*y-x,3*(z-2*y+x),3*(y-x)
    (a,b,c),(h,i,j)=[coeff([getattr(pt,axis) for pt in edge]) for axis in ('real','imag')]
    d=a*i-b*h
    if not d:
        return False
    u=(c*h-a*j)/d
    v=u*u-(b*j-c*i)/d
    return 0<u<2 and v>0 and 1-u+v>0 and u*u>4*v

def simple_inflection(edge):
    """One simple interior curvature root, with strictly forward motion."""
    if len(edge)!=4:
        return False
    p,q,r,s=edge
    a,b,c=q-p,r-q,s-r
    if cross(a,b)*cross(b,c)>=0:
        return False
    # Bernstein derivatives in both coordinates must never reverse.
    for axis in ('real','imag'):
        values=[getattr(v,axis) for v in (a,b,c)]
        if min(values)<0<max(values):
            return False
    return all((v.conjugate()*(s-p)).real>0 for v in (a,b,c))

def classify(row,edges):
    which=row['Edge']
    if not which.isdigit():
        return 'unresolved location'
    i=int(which)
    left,right=edges[i],edges[(i+1)%len(edges)]
    category=row['Classification']
    if category=='internal bend change':
        if loop(left):
            return 'interior self-intersection'
        if simple_inflection(left):
            return 'single monotone cubic inflection'
        return 'nonmonotone or multiple inflection'
    if category=='acute narrowing':
        left,right=edges[i-1],edges[i]
        apex=right[0]
        u,v=left[-2]-apex,right[1]-apex
        if not u or not v:
            return 'degenerate flank'
        if cross(u,v)==0 and (u.conjugate()*v).real>0:
            return 'coincident flank tangents'
        return 'narrow line vertex' if len(left)==len(right)==2 else 'narrow curved vertex'
    if left[-1]!=right[0]:
        return ('sub-unit seam / ' if abs(left[-1]-right[0])<=.001 else 'skipped segment / ')+category
    u,v=left[-1]-left[-2],right[1]-right[0]
    if not u or not v:
        return 'zero endpoint derivative'
    if (u.conjugate()*v).real<=0:
        return 'nonforward tangent'
    if cross(u,v)==0:
        return 'tangent with curvature step' if category=='curvature mismatch' else 'tangent reversal of bend'
    kind='curve to curve' if len(left)==len(right)==4 else 'line and curve'
    return kind+' / '+category
