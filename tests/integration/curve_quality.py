"""Review short turns and rapid curvature changes, including closed seams."""
from math import atan2, degrees
def angle(u,v):
    z=u.conjugate()*v
    return degrees(atan2(z.imag,z.real))

def inspect(edges):
    turns=[]
    for a,b in zip(edges,edges[1:]+edges[:1]):
        u,v=a[-1]-a[-2],b[1]-b[0]
        if min(abs(u),abs(v))<.001:
            yield 'zero handle'
            turns.append(0)
            continue
        change=angle(u,v)
        turns.append(change)
        if 1<abs(change)<20 and min(abs(u),abs(v))>1:
            yield 'tangent break'
        if abs(change)>174:
            yield 'foldback'
        if len(a)==4:
            p,q,r,t=a
            angles=[]
            for i in range(9):
                z=i/8
                d=(q-p)*(1-z)**2+2*(r-q)*z*(1-z)+(t-r)*z*z
                if i:angles.append(angle(prev,d))
                prev=d
            if min(angles)<-1 and max(angles)>1 and abs(t-p)<90:
                yield 'short reversal'
    for i,a in enumerate(edges):
        if abs(a[-1]-a[0])<24 and turns[i]*turns[i-1]<0 and min(abs(turns[i]),abs(turns[i-1]))>5:
            yield 'jagged join'

def scan(commands):
    for op,pts in commands:
        if op=='moveTo':
            edges=[]
            first=last=complex(*pts[0])
            continue
        edge=(last,first) if op=='closePath' else (last,*(complex(*p) for p in pts))
        if abs(edge[-1]-last)>.001:
            edges.append(edge)
        last=edge[-1]
        if op=='closePath':
            yield from inspect(edges)
        if op=='endPath':
            yield 'open path'

def controls():
    for rot in (1,1j,-1,-1j):
        for chain,signal in [
            ([(0,100),(100,100+100j),(100+100j,100j),(100j,0)],None),
            ([(0,100),(100,110+5j),(110+5j,210+5j)],'jagged join'),
            ([(0,100),(100,130+4j,170+60j,200+100j)],'tangent break'),
            ([(0,25+20j,50-20j,75)],'short reversal')]:
            path=[tuple(z*rot for z in e) for e in chain]
            for run in [path,[e[::-1] for e in path[::-1]]]:
                found=set(inspect(run))
                assert (signal in found if signal else not found),(found,signal)
if __name__=='__main__':
    controls()
