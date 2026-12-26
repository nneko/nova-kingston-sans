"""Geometric invariants for the curved K, the two B counters and fused Æ."""
import design_metrics as dm
import math
from fontTools.pens.recordingPen import RecordingPen
from fontTools.misc.bezierTools import cubicPointAtT

def point(pt,style):
    x,y=pt
    if style=='Italic':
        x-=math.tan(math.radians(10))*y
    if style=='Monospace':
        x/=1.12
    return complex(x,y)

def arc(prev,pts,style,index):
    a,b,c,d=[point(p,style) for p in (prev,*pts)]
    chord=d-a
    u,v=(b-a)/chord,(c-a)/chord
    # The inner rising edge is interrupted by the descending leg.
    lo,hi=[(.040,.044),(-.031,-.029),(.029,.034),(-.033,-.028),(-.016,-.013)][index]
    assert lo<u.imag<hi and abs(u.imag-v.imag)<.0001,(style,index,u,v)
    assert abs(u.real+v.real-1)<.0001
    assert abs(u.real-(1/3-3*u.imag**2/4))<.0001,(style,index,u)
    assert u.imag*chord.real>0
    assert (chord.imag*chord.real>0)==(index in (0,1,4))

def check(font,style):
    gs=font.getGlyphSet()
    def get(c):
        p=RecordingPen()
        gs[font.getBestCmap()[ord(c)]].draw(p)
        return [(op,tuple((x/dm.P1,y/dm.P1) for x,y in pts)) for op,pts in p.value]
    for c in 'ÆǢǼ':
        flats=[]
        for op,pts in get(c):
            if op=='lineTo' and abs(prev[1])<.01 and abs(pts[0][1])<.01:
                flats.append(abs(pts[0][0]-prev[0]))
            if pts:
                prev=pts[-1]
        assert max(flats,default=0)>(565 if style=='Monospace' else 800),(style,c,flats)
    for c in 'BＢ':
        cmds=get(c)
        starts=[i for i,(op,_) in enumerate(cmds) if op=='moveTo']
        assert len(starts)==3
        for j in (1,2):
            contour=cmds[starts[j]:starts[j+1] if j==1 else len(cmds)]
            runs=[]
            for op,pts in contour:
                if op=='lineTo' and 600<prev[1]<880 and abs(prev[1]-pts[0][1])<.01:
                    assert abs(prev[0]-pts[0][0])>110
                    runs.append(prev[1])
                if op=='curveTo':
                    path=[point(x,style) for x in (prev,*pts)]
                    tangents=[b-a for a,b in zip(path,path[1:])]
                    for a,b in zip(tangents,tangents[1:]):
                        assert (a.conjugate()*b).imag>=-.01,(style,c,path)
                    if 600<prev[1]<880 or 600<pts[-1][1]<880:
                        assert all(t.imag>=-.001 for t in tangents),(style,c,path)
                if pts:
                    prev=pts[-1]
            assert len(runs)==1,(style,c,runs)

def round_tip(commands,site,style):
    """Recognize the tangent reversal at the end of a semicircular K terminal."""
    for i,(op,pts) in enumerate(commands):
        if op!='curveTo' or pts[-1]!=site or i<5:
            continue
        first=commands[i-4][1][-1]
        center=(complex(*first)+complex(*site))/2
        radius=abs(complex(*first)-center)
        if abs(radius-{'SemiBold':103,'Bold':115}[style])>.01:
            continue
        prev=first
        tangent=complex(*first)-complex(*commands[i-4][1][-2])
        for kind,points in commands[i-3:i+1]:
            assert kind=='curveTo'
            direction=complex(*points[0])-complex(*prev)
            assert abs((direction/tangent).imag)<.0001 and (direction/tangent).real>0
            for n in range(17):
                sample=complex(*cubicPointAtT(prev,*points,n/16))
                assert abs(abs(sample-center)-radius)<.001
            tangent=complex(*points[-1])-complex(*points[-2])
            prev=points[-1]
        after=commands[i+1][1]
        direction=complex(*after[0])-complex(*site)
        assert abs((direction/tangent).imag)<.0001 and (direction/tangent).real>0
        arc(site,after,style,1)
        return True
    return False
