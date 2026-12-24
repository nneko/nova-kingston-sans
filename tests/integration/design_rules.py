"""Release scope, shaped positions and invariant geometry for optical revisions."""
from pathlib import Path
import hashlib
import json
import string
import unicodedata
import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen, replayRecording

STYLES = ('Regular', 'SemiBold', 'Bold', 'Italic', 'Monospace')
EDITABLE = set(json.loads(Path('tests/fixtures/optical-scope.json').read_text())['characters'])


def protected(font):
    """Fingerprint only the glyph programs outside the approved design scope."""
    editable = {font.getBestCmap()[ord(c)] for c in EDITABLE}
    programs = font['CFF '].cff[0].CharStrings
    h = hashlib.sha256()
    for name in font.getGlyphOrder():
        if name not in editable:
            data = programs[name].bytecode
            h.update(name.encode() + b'\0' + len(data).to_bytes(4, 'big') + data)
    return h.hexdigest()


def shape(font, text, kern=True):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {'kern': kern})
    return [(g.codepoint, p.x_advance, p.x_offset) for g,p in zip(buf.glyph_infos,buf.glyph_positions)]


def require_features(f):
    features = {r.FeatureTag for r in f['GPOS'].table.FeatureList.FeatureRecord}
    assert {'kern', 'mark'} <= features, features
    assert f['GPOS'].table.LookupList.Lookup


def bounds(commands):
    p = BoundsPen(None)
    replayRecording(commands,p)
    return p.bounds


def pieces(commands):
    result = []
    for op, pts in commands:
        if op == 'moveTo':
            result.append([])
        result[-1].append((op, pts))
    assert all(c[-1][0] == 'closePath' for c in result)
    return result


def stems(commands, y):
    xs = []
    for contour in pieces(commands):
        prev = contour[0][1][0]
        for op, pts in contour[1:]:
            if not pts:
                continue
            end = pts[-1]
            if op == 'lineTo' and min(prev[1],end[1]) <= y < max(prev[1],end[1]):
                xs.append(prev[0]+(end[0]-prev[0])*(y-prev[1])/(end[1]-prev[1]))
            prev = end
    xs.sort()
    return [r-l for l,r in zip(xs[::2],xs[1::2])]


def weight_band(width, standard):
    # The N has optical compensation of up to 12 units on a 216-unit stem.
    assert .93 * standard <= width <= 1.07 * standard, (width, standard)


def check_stems(font, style):
    g = font.getGlyphSet()
    def read(c):
        pen = RecordingPen()
        g[font.getBestCmap()[ord(c)]].draw(pen)
        return pen.value
    ref = stems(read('H'), 320)[0]
    nominal = dict(Regular=170, Italic=170, SemiBold=216, Bold=242, Monospace=190.4)[style]
    assert abs(ref-nominal) < .1, (style,ref)
    for c in 'NMKRhftrl':
        widths = stems(read(c), 730 if c=="N" else 500 if c in "hftlr" else 320)
        assert widths, (style,c)
        for w in (widths if c in 'Nh' else widths[:1]):
            weight_band(w,ref)
    for scale in (.9,1.1):
        try:
            weight_band(ref*scale,ref)
        except AssertionError:
            continue
        raise AssertionError('Out-of-band stem accepted')

def check_derivatives(font,style):
    """Detached marks must not redraw the underlying letter or its counters."""
    gs = font.getGlyphSet()
    cm = font.getBestCmap()
    def read(c):
        p = RecordingPen()
        gs[cm[ord(c)]].draw(p)
        return pieces(p.value)
    for c in EDITABLE:
        seq = unicodedata.normalize('NFD',c)
        if len(seq)<2 or seq[0] not in string.ascii_letters:
            continue
        base = read(seq[0])
        composite = read(c)
        if c in 'ĄŢţ':
            # Attached marks change the perimeter. Compare the stem/body above the join.
            for y in (200,400,600,800):
                a,b = (stems(sum(parts,[]),y) for parts in (base,composite))
                assert len(a)==len(b) and all(abs(x-z)<.03 for x,z in zip(a,b)), (style,c,y,a,b)
            continue
        assert len(composite)>len(base), (style,c)
        dx = bounds(composite[0])[0]-bounds(base[0])[0]
        for i,contour in enumerate(base):
            actual=composite[i]
            assert len(actual)==len(contour),(style,c)
            for (op,pts),(other,points) in zip(contour,actual):
                assert op==other and len(pts)==len(points),(style,c)
                for (x,y),(u,v) in zip(pts,points):
                    # Historic t/cedilla accents have a slightly lower ascender.
                    tol=3.25 if c=='ț' and y>1100 else .01
                    assert abs(u-x-dx)<.01 and abs(v-y)<tol,(style,c,x,y,u,v)

def check_arc_revision(font,style):
    """Check actual outlines in design coordinates, including implied closures."""
    import math
    from statistics import median
    from fontTools.pens.areaPen import AreaPen
    from fontTools.pens.perimeterPen import PerimeterPen
    from dimples import scan
    gs=font.getGlyphSet()
    cm=font.getBestCmap()
    def commands(c):
        p=RecordingPen()
        gs[cm[ord(c)]].draw(p)
        return p.value
    from pinches import scan as pinch_scan
    assert not list(pinch_scan(commands('Ą'))), (style, 'Ą', 'pinched ogonek attachment')
    def normalized(p):
        x,y=p
        if style=='Italic':
            x-=math.tan(math.radians(10))*y
        if style=='Monospace':
            x/=1.12
        return complex(x,y)
    def edges(contour):
        last=start=normalized(contour[0][1][0])
        for op,points in contour[1:]:
            pts=[normalized(p) for p in points] if points else [start]
            if abs(pts[-1]-last)>.001:
                yield [last,*pts]
            last=pts[-1]
    def tangents(contour):
        segs=list(edges(contour))
        for left,right in zip(segs,segs[1:]+segs[:1]):
            u=left[-1]-left[-2]
            v=right[1]-right[0]
            assert abs(u)*abs(v)>0
            yield abs(u/abs(u)-v/abs(v))
    # Both edges of the attached ogonek must continue the leg smoothly.
    rim=pieces(commands('Ą'))[0]
    segments=list(edges(rim))
    joins=[error for segment,error in zip(segments,tangents(rim))
           if segment[-1].real>800 and -550<segment[-1].imag<180]
    assert len(joins)>=2 and max(joins)<.001,(style,'Ą','leg tangent',joins)
    def fillets(contour,radius):
        found=0
        for seg in edges(contour):
            if len(seg)!=4:
                continue
            a,b,c,d=seg
            u,v=b-a,d-c
            theta=math.acos(max(-1,min(1,(u.conjugate()*v).real/(abs(u)*abs(v)))))
            if theta<.6:
                continue
            r=abs(d-a)/(2*math.sin(theta/2))
            if abs(r-radius)<.1:
                h=4*r*math.tan(theta/4)/3
                assert max(abs(abs(u)-h),abs(abs(v)-h))<.1,(style,r)
                found+=1
        return found
    radius={'Regular':38,'Italic':38,'Monospace':38,'SemiBold':48.3,'Bold':54.1}[style]
    for c in 'AＡ':
        outside,inside=pieces(commands(c))
        assert max(tangents(outside))<.001 and max(tangents(inside))<.001,(style,c)
        assert fillets(inside,radius/5)==3 and fillets(outside,radius/5)==2,(style,c)
        feet=[(a.real,b.real) for a,b in (s for s in edges(outside) if len(s)==2)
              if abs(a.imag)<.01 and abs(b.imag)<.01]
        assert len(feet)==2 and abs(abs(feet[0][1]-feet[0][0])-abs(feet[1][1]-feet[1][0]))<.02,(style,c,feet)
        x,_,u,_=bounds(inside)
        assert x<u and min(abs(a-b) for a,b in feet)>radius*.4,(style,c)
    for c in 'zźżžẓｚ':
        body=pieces(commands(c))[0]
        assert not list(scan(body)),(style,c,'dimple or inflection')
        # The two intentional internal corners remain sharp.
        assert sum(t>.001 for t in tangents(body))<=4,(style,c)
        for a,b in zip(list(edges(body)),list(edges(body))[1:]):
            if len(a)==4 and len(b)==2 and abs(b[1].imag-b[0].imag)>300:
                u=a[-1]-a[-2];v=b[1]-b[0]
                assert abs(u/abs(u)-v/abs(v))<.001,(style,c,'diagonal')
    def weight(c):
        a,p=AreaPen(gs),PerimeterPen(gs)
        gs[cm[ord(c)]].draw(a)
        gs[cm[ord(c)]].draw(p)
        return abs(2*a.value/p.value)
    for row in ('⁰¹²³⁴⁵⁶⁷⁸⁹','₀₁₂₃₄₅₆₇₈₉'):
        ref=median(weight(c) for c in row[4:])
        for i in (0,2,3):
            weight_band(weight(row[i]),ref)


def check_capital_n(font, style):
    """Measure the arch in upright space, independently of Bezier segmentation."""
    import math
    from fontTools.pens.transformPen import TransformPen
    from fontTools.misc.transform import Transform
    slope = math.tan(math.radians(10)) if style == 'Italic' else 0
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    def read(c):
        p = RecordingPen()
        glyphs[cmap[ord(c)]].draw(TransformPen(p, Transform(1,0,-slope,1,0,0)))
        return pieces(p.value)
    master = read('N')[0]
    weight = dict(Regular=170, Italic=170, SemiBold=216, Bold=242, Monospace=190.4)[style]
    left, bottom, right, top = bounds(master)
    assert abs(bottom)<.01 and abs(top-1460)<.01
    lines, curves = [], []
    for op, pts in master:
        if op=='lineTo' and abs(pts[0][1]-last[1])>100:
            assert abs(pts[0][0]-last[0])<.01, (style,'bowed or tilted stem')
            lines.append(last[0])
        if op=='curveTo':
            curves.append([complex(*last),*(complex(*a) for a in pts)])
        if pts:
            last=pts[-1]
    assert len(lines)==4, (style,"N requires an uninterrupted sweep to the foot",lines)
    x0,x1,x2,x4=sorted(lines)
    for w in (x1-x0,x4-x2):
        assert abs(w-weight)<.02*weight, (style,'stem',w)
    def samples(c):
        a,b,d,e=c
        for j in range(65):
            t=j/64
            yield a*(1-t)**3+3*b*t*(1-t)**2+3*d*t*t*(1-t)+e*t**3
    upper=[z for c in curves if c[3].real>c[0].real and c[3].imag<c[0].imag for z in samples(c)]
    lower=[z for c in curves if c[3].real<c[0].real and c[3].imag>c[0].imag for z in samples(c)]
    def height_at(x):
        a=max((z for z in upper if z.real<=x),key=lambda z:z.real)
        b=min((z for z in upper if z.real>x),key=lambda z:z.real)
        return a.imag+(b.imag-a.imag)*(x-a.real)/(b.real-a.real)
    # The clear span shrinks with weight. Compare rise and landing to
    # the construction chord in upright coordinates, across the whole arm.
    w=(x4-x2)/.99
    gap=x2-x1
    for j in range(1,20):
        x=x1+gap*j/20
        t=(x-x1+.41*w)/(gap+1.21*w)
        y=(top-.15*w)*(1-t)+.605*w*t+.43*gap*t*(1-t)
        assert abs(height_at(x)-y)<.005*weight,(style,'N sweep',x,y,height_at(x))
    # A vertical slice overstates the weight of the descending stroke.
    # Measure from the upper edge to the nearest point on the underside.
    widths=[]
    for fraction in (.23,.45,.65,.82,.93):
        x=x1+(x2-x1)*fraction
        point=min(upper,key=lambda z:abs(z.real-x))
        width=min(abs(point-z) for z in lower)
        weight_band(width,weight)
        widths.append(width)
    assert .94<widths[-1]/widths[0]<.995,(style,'missing optical taper',widths)
    for c in 'ÑŃŅŇǸṄṆṈＮǊǋ№Ⓝ🄝🄽🅝🅽':
        contours=read(c)
        body=contours[-1 if c in 'Ⓝ🄽🅝🅽' else 0]
        # Enclosed negative letters reverse winding. Check the two posts
        # and full-length diagonal even when the frame needs a different scale.
        l,b,r,t=bounds(body)
        posts=[]
        for op,pts in body:
            if op=='closePath':op,pts='lineTo',body[0][1]
            if op=='lineTo' and abs(pts[-1][1]-prev[1])>.1*(t-b):
                assert abs(pts[-1][0]-prev[0])<.03,(style,c)
                posts.append(abs(pts[-1][1]-prev[1])/(t-b))
            if pts:prev=pts[-1]
        assert len(posts)==4 and sum(p>.85 for p in posts)==2,(style,c,posts)

    # Check the white space immediately above the foot as well as the
    # visible stroke. A short diagonal leaves a vertical ledge here.
    for c in 'NÑŃŅŇǸṄṆṈＮǊǋ№Ⓝ🄝🄽🅝🅽ƝȠ':
        body=read(c)[-1 if c in 'Ⓝ🄽🅝🅽' else 0]
        vertical=[]
        arcs=[]
        first=last=body[0][1][0]
        for op,pts in body[1:]:
            end=pts[-1] if pts else first
            if op=='curveTo':
                arcs.append([complex(*last),*(complex(*a) for a in pts)])
            elif abs(last[1]-end[1])>150:
                assert abs(last[0]-end[0])<.03,(style,c,'post angle')
                vertical.append((end[0],min(last[1],end[1]),max(last[1],end[1])))
            last=end
        assert len(vertical)==4,(style,c,vertical)
        left_post,left_inner,right_inner,right_post=sorted(vertical)
        cap=bounds(body)[3] if c!='Ɲ' else 1460
        base=cap-1460 if c=='Ƞ' else bounds(body)[1]
        span=cap-base
        assert .14<(right_inner[1]-base)/span<.42,(style,c,'right shoulder',right_inner)
        lo,hi=left_inner[0],right_inner[0]
        # Sample both flanks independently of segmentation and winding.
        sweep=[z for arc in arcs for z in samples(arc) if lo<z.real<hi and base<z.imag<cap]
        for fraction in (.4,.6,.8,.94):
            section=[(z.imag-base)/span for z in sweep if abs((z.real-lo)/(hi-lo)-fraction)<.004]
            assert section and max(section)-min(section)>.08,(style,c,fraction)
            if fraction==.94:
                assert min(section)<.115 and max(section)<.43,(style,c,'stopped early',min(section),max(section))

        if c!='Ƞ':  # The long leg continues below the left foot.
            flats=[]
            prev=body[0][1][-1]
            for op,pts in body[1:]:
                end=pts[-1] if pts else body[0][1][-1]
                if op!='curveTo' and max(abs(prev[1]-base),abs(end[1]-base))<.01:
                    if abs(end[0]-prev[0])>1:
                        flats.append(abs(end[0]-prev[0]))
                prev=end
            assert len(flats)==2 and abs(flats[0]-flats[1])<.01,(style,c,'unequal feet',flats)
            assert min(flats)>.45*(left_inner[0]-left_post[0]),(style,c,'short flat',flats)
        if c=='Ɲ':  # The hook takes the place of the ordinary crown.
            continue
        def curvature(a,b,d,e):
            u=b-a
            return (u.conjugate()*(d-a)).imag/abs(u)**3
        crown=0
        for first_arc,next_arc in zip(arcs,arcs[1:]):
            z=first_arc[-1]
            if abs(z-next_arc[0])>.01 or abs(z.imag-cap)>.01 or z.real>left_inner[0]:
                continue
            u=z-first_arc[-2]
            v=next_arc[1]-z
            assert abs(u/abs(u)-v/abs(v))<.001 and abs(u.imag)<.01,(style,c,'crown tangent')
            k1=-curvature(*reversed(first_arc))
            k2=curvature(*next_arc)
            assert k1*k2>0 and abs(k1/k2-1)<.01,(style,c,'crown curvature',k1,k2)
            crown+=1
        assert crown==1,(style,c,'missing crown')
