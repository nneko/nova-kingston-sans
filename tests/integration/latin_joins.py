"""Detect closed hook apertures, full-height strokes and warped K flanks."""
import design_metrics as dm
from pathlib import Path
import math
from fontTools.pens.recordingPen import RecordingPen
from fontTools.misc.bezierTools import cubicPointAtT
import uharfbuzz as hb

def check(commands,c,style):
    points=[]
    arms=0
    for op,v in commands:
        if op=='moveTo':
            prev=v[0]
            first=prev
        elif op=='curveTo':
            chord=complex(*v[-1])-complex(*prev)
            if c in 'KĶǨƘＫ' and abs(chord)>260 and 0<prev[1]<1460 and 0<v[-1][1]<1460:
                from capital_curves import arc
                arc(prev,v,style,arms)
                arms+=1
            points.extend(cubicPointAtT(prev,*v,i/64) for i in range(1,65))
            prev=v[-1]
        elif op=='lineTo':
            if c in 'ƑƤƬ' and v[0][0]-prev[0]>240 and prev[1]>1400:
                assert abs(v[0][1]-prev[1])<.01
                x,y=prev
                # Ignore the intentional root and measure the underside of the free tip.
                nearby=[b-y for a,b in points if x+120<a<v[0][0] and b>y-40]
                assert nearby and min(nearby)>50,(style,c,min(nearby,default=None))
                arms+=1
            if c in 'Łł':
                dx,dy=(u-t for u,t in zip(v[0],prev))
                if abs(dx)>85 and .35<dy/dx<.62 and 400<prev[1]<1100:
                    assert 400<v[0][1]<1100
                    arms+=1
            prev=v[0]
        elif op=='closePath':
            prev=first
    assert arms==(1 if c in 'ƑƤƬ' else 5 if c in 'KĶǨƘＫ' else 4),(style,c,arms)


def extension_joins(commands,c,style):
    """Inspect attachment tangents, including short segments ignored by large-curve scans."""
    contours=[]
    for op,v in commands:
        if op=='moveTo':
            start=last=complex(*v[0])
            edges=[]
            continue
        points=[last]+([start] if op=='closePath' else [complex(*p) for p in v])
        if abs(points[0]-points[-1])>.006:
            edges.append(points)
        last=points[-1]
        if op=='closePath':
            assert edges,(style,c,'empty')
            contours.append(edges)
    comma=c in 'ŖŗĢĶķĻļŅņ'
    def inside(y):
        if comma:return y<0
        if c in 'Çç':return y<75
        if c in 'Ęę':return y<125
        if c=='ƞ':return y<330
        if c=='Ɵ':return 530<y<930
        return y>(680 if c.islower() else 970)
    if comma:
        marks=[e for e in contours if max(p.imag for edge in e for p in edge)<0]
        assert len(marks)==1,(style,c,'detached comma')
        heights=[p.imag for edge in marks[0] for p in edge]
        assert -150<max(heights)<-55 and -480<min(heights)<-340,(style,c,'comma clearance')
    else:
        assert len(contours)==(3 if c=='Ɵ' else 2 if c in 'ƠơƢƣę' else 1),(style,c,len(contours))
    if c in 'Ęę':
        # A tangent join can still hide a tight hairpin at the foot.
        # Sample the inside return in design units, including its endpoints.
        radii=[]
        for edges in contours:
            for edge in edges:
                if len(edge)!=4:continue
                a,b,d,e=edge
                for i in range(129):
                    t=i/128
                    s=1-t
                    pos=s**3*a+3*s*s*t*b+3*s*t*t*d+t**3*e
                    if not -40<=pos.imag<=5:continue
                    vel=3*(s*s*(b-a)+2*s*t*(d-b)+t*t*(e-d))
                    acc=6*(s*(d-2*b+a)+t*(e-2*d+b))
                    det=abs((vel.conjugate()*acc).imag)
                    if det:radii.append(abs(vel)**3/det)
        assert radii and min(radii)>5,(style,c,'ogonek turn radius',min(radii,default=0))
    for edges in contours:
        for a,b in zip(edges,edges[1:]+edges[:1]):
            if not inside(a[-1].imag):continue
            u=a[-1]-a[-2]
            v=b[1]-b[0]
            if min(abs(u),abs(v))<.003:continue
            turn=abs(math.degrees(math.atan2((u.conjugate()*v).imag,(u.conjugate()*v).real)))
            assert turn<3,(style,c,'attachment kink',a[-1],turn)

def ogonek_envelope(font,letter,style):
    import pathops
    def ink(c):
        result=pathops.Path()
        font.draw_glyph_with_pen(font.get_nominal_glyph(ord(c)),result.getPen())
        return result.transform(1/dm.P1,0,0,1/dm.P1,0,0)
    base=ink('E' if letter=='Ę' else 'e')
    composed=ink(letter)
    assert composed.bounds[1]<-300
    # Only the attachment below the bowl can change the silhouette.
    # Check the entire bottom arm, including the far side of the joint.
    band=pathops.Path()
    pen=band.getPen()
    pen.moveTo((-600,100))
    pen.lineTo((2600,100))
    # The lower-case inner bowl above 190 has its own optical tangent.
    top=300 if letter=="Ę" else 190
    pen.lineTo((2600,300))
    if letter=='ę':
        pen.lineTo((650,300))
        pen.lineTo((650,top))
    pen.lineTo((-600,top))
    pen.closePath()
    a=pathops.op(composed,band,pathops.PathOp.INTERSECTION)
    b=pathops.op(base,band,pathops.PathOp.INTERSECTION)
    error=pathops.op(a,b,pathops.PathOp.XOR)
    assert sum(abs(contour.area) for contour in error.contours)<1,(style,letter,error.area)

def design_commands(p,c,style):
    from design_rules import mono_masters,check_master
    if style=='Monospace' and c in mono_masters():
        check_master(c,p.value)
        return None
    f=dm.STYLES[style].inherited
    return [(op,tuple((x/f,y/f) for x,y in pts)) for op,pts in p.value]

if __name__=='__main__':
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        f=hb.Font(hb.Face(Path('build/core/opentype/NovaKingstonSans-'+style+'.otf').read_bytes()))
        for c in 'KĶǨƘＫƑƤƬŁł':
            p=RecordingPen()
            f.draw_glyph_with_pen(f.get_nominal_glyph(ord(c)),p)
            commands=design_commands(p,c,style)
            if commands is not None:check(commands,c,style)
        for c in 'ƞƟƠơƢƣŖŗĢĶķĻļŅņÇçĘę':
            p=RecordingPen()
            f.draw_glyph_with_pen(f.get_nominal_glyph(ord(c)),p)
            commands=design_commands(p,c,style)
            if commands is not None:extension_joins(commands,c,style)
        from latin_attachments import check as check_attachment
        for c in 'ƀŢţȡȢȣȵȿɀɇɏ':
            p=RecordingPen()
            f.draw_glyph_with_pen(f.get_nominal_glyph(ord(c)),p)
            commands=design_commands(p,c,style)
            if commands is not None:check_attachment(commands,c,style)
        for c in 'Ęę':
            if style=='Monospace':
                from design_rules import check_master
                pen=RecordingPen()
                f.draw_glyph_with_pen(f.get_nominal_glyph(ord(c)),pen)
                check_master(c,pen.value)
            else:
                ogonek_envelope(f,c,style)
        print(style,'checked')
