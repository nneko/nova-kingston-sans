"""Measure outline sections independently from the optical scanline summary."""
import design_metrics as metrics
from fontTools.pens.recordingPen import RecordingPen
from fontTools.misc.bezierTools import curveLineIntersections
from statistics import median
from string import ascii_lowercase
import csv
import math
import uharfbuzz as hb


def sections(font, char, shear):
    pen = RecordingPen()
    font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), pen)
    edges = []
    for op, pts in pen.value:
        pts = [(x-shear*y, y) for x, y in pts]
        if op == 'moveTo':
            previous = start = pts[0]
            continue
        if op == 'closePath':
            pts = [start]
        edges.append([previous] + pts)
        previous = pts[-1]
    xx = [x for segment in edges for x, y in segment]
    center = (max(xx)+min(xx))/2

    def intercepts(x, slope=0, y=0):
        hits = []
        # Axis along (slope, 1). Projection works for both lines and cubics.
        norm = math.hypot(slope, 1)
        for segment in edges:
            points = [((u-x-slope*(v-y))/norm, (v-y+slope*(u-x))/norm) for u,v in segment]
            if min(a for a,b in points)>0 or max(a for a,b in points)<0:
                continue
            if len(points)==2:
                (a,b),(c,d)=points
                if a!=c:
                    hits.append(b-a*(d-b)/(c-a))
            else:
                hits.extend(hit.pt[1] for hit in curveLineIntersections(points,[(0,-5000),(0,5000)]))
        return sorted(hits)

    hits = intercepts(center)
    if char != 's':
        return min(b-a for a,b in zip(hits[::2],hits[1::2]) if b-a>10)
    assert len(hits)==6, hits
    mid = sum(hits[2:4])/2
    left, right = [intercepts(center+dx) for dx in (-10,10)]
    tangent = (sum(right[2:4])-sum(left[2:4]))/40
    normal = intercepts(center,-tangent,mid)
    spine = min(v for v in normal if v>0)-max(v for v in normal if v<0)
    return hits[1]-hits[0], spine, hits[5]-hits[4]


def validate(styles,fonts,validation,out):
    with (out/'lowercase.csv').open('x') as report:
        writer=csv.writer(report)
        writer.writerow(['Style','Glyph','Vertical lower quartile','Horizontal lower quartile','Equivalent width'])
        for style,font in zip(styles,fonts):
            with (validation/'widths'/(style+'.csv')).open() as source:
                rows={int(row['code']):row for row in csv.DictReader(source)}
            data={}
            for char in ascii_lowercase+'47':
                row=rows[ord(char)]
                values=[round(float(row[k])*2,3) for k in ('v25','h25','optical')]
                assert min(values)>0
                data[char]=values
                writer.writerow([style,char,*values])
            shear=math.tan(math.radians(10)) if style=='Italic' else 0
            lo,spine,hi=sections(font,'s',shear)
            four,seven=[sections(font,c,shear) for c in '47']
            typical=median(data[c][0] for c in ascii_lowercase)
            print(style,'s bottom / normal spine / top, 4, 7, median vertical',
                  *[round(v,2) for v in [lo,spine,hi,four,seven,typical]])
            # Compare approximate stroke measures, independent of the exact CFF lock.
            assert abs(data['s'][0]/typical-1)<.03
            assert abs(spine/typical-1)<.12
            assert max(abs(v/u-1) for v in (lo,hi) for u in (four,seven))<.07


def check_greek(font,style):
    iota,upsilon,y,mark_x,mark_y=metrics.STYLES[style].greek
    scale=metrics.STYLES[style].inherited
    for base,composed,x in [('ι','ΐ',iota),('υ','ΰ',upsilon)]:
        sequences=[]
        for text in (composed,base+'\u0344',base+'\u0308\u0301'):
            buf=hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(font,buf)
            sequences.append([(g.codepoint,p.x_advance,p.x_offset,p.y_offset)
                              for g,p in zip(buf.glyph_infos,buf.glyph_positions)])
        assert sequences[0]==sequences[1]==sequences[2]
        a,b=sequences[0]
        assert a[0]==font.get_nominal_glyph(ord(base)) and a[1]==font.get_glyph_h_advance(a[0])
        assert b[0]==font.get_nominal_glyph(0x344) and b[1]==0
        assert (a[1]+b[2]+mark_x,mark_y+b[3])==(x,y),(style,base,b)
        mark=font.get_glyph_extents(b[0])
        clearance=mark.y_bearing+mark.height+b[3]-font.get_glyph_extents(a[0]).y_bearing
        assert 100<=clearance/scale<=200,(style,base,clearance)


def body(font,cp,scale,source=None):
    p=RecordingPen()
    gid=font.get_nominal_glyph(cp)
    if source is None:
        font.draw_glyph_with_pen(gid,p)
    else:
        p.value=source
    edges=[]
    for op,pts in p.value:
        if op=='moveTo':
            a=start=pts[0]
            continue
        if op=='closePath':
            pts=[start]
        edges.append([a,*pts])
        a=pts[-1]
    offset=font.get_glyph_h_advance(gid)/2
    profile=[]
    for level in range(60,1000,10):
        y=level*scale
        xs=[]
        for seg in edges:
            if not min(q[1] for q in seg)<=y<max(q[1] for q in seg):continue
            if len(seg)==2:
                (x1,y1),(x2,y2)=seg
                xs.append(x1+(x2-x1)*(y-y1)/(y2-y1))
            else:
                xs.extend(h.pt[0] for h in curveLineIntersections(seg,[(-5000,y),(5000,y)]))
        profile.append(sorted(x-offset for x in xs))
    return profile



def derived(styles,fonts,out):
    with (out/'s-variants.csv').open('x') as file:
        writer=csv.writer(file)
        writer.writerow(['Style','Unicode','Letter','Maximum edge difference in font units'])
        for style,font in zip(styles,fonts):
            scale=metrics.STYLES[style].scale
            base=body(font,115,scale)
            for char in 'śŝşšșṡṣṥṧṩｓ':
                sample=body(font,ord(char),scale)
                reference=base
                if style=='Monospace' and char=='ş':
                    # The integrated Mono cedilla has its own locked outline.
                    from design_rules import mono_masters, check_master
                    p=RecordingPen()
                    font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)),p)
                    check_master(char,p.value)
                    reference=body(font,ord(char),scale,mono_masters()[char])
                # Half-advance rounding shifts the fullwidth profile uniformly.
                shift=0
                if char=='ｓ' and style!='Monospace':
                    narrow,wide=[font.get_glyph_h_advance(font.get_nominal_glyph(ord(ch))) for ch in ('s',char)]
                    shift=(wide-narrow)/2-metrics.fullwidth_offset(style,narrow,wide)
                assert all(len(a)==len(b) for a,b in zip(reference,sample)),(style,char)
                error=max(abs(x-y-shift) for a,b in zip(reference,sample) for x,y in zip(a,b))
                writer.writerow([style,f'U+{ord(char):04X}',char,round(error,4)])
                # Preserve the existing integrated cedilla, measured separately from detached accents.
                assert error<=(12 if char=='ş' and style!='Monospace' else .01),(style,char,error)
