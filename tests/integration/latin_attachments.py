"""Check the transition into attached marks and both sides of the Ou bowl."""
import design_metrics as dm
import math
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
import pathops
from fontTools.pens.recordingPen import RecordingPen,replayRecording
from fontTools.svgLib.path import parse_path
sys.path[:0]=['aux','tests/integration']
from site_evidence import contours,segments,invalid
from curve_review import loop

def check(commands,c,style):
    label=style,c
    paths=[list(segments(part)) for part in contours(commands)]
    assert len(paths)=={'ƀ':2,'Ţ':1,'ţ':1,'ȡ':2,'Ȣ':3,'ȣ':3,'ȵ':1,'ȿ':1,'ɀ':1,'ɏ':1,'ɇ':2}[c],label
    shape=pathops.Path()
    replayRecording(commands,shape.getPen())
    clean=pathops.simplify(shape)
    assert len(clean)==len(paths) and abs(abs(clean.area)-abs(shape.area))<1,label
    if c=='ƀ':
        assert min(abs(t.area) for t in clean.contours)>150000,label
        outer=paths[0]
        i,=[j for j,e in enumerate(outer) if len(e)==2 and e[0].imag>990 and e[-1].real-e[0].real>180]
        for a,b in zip(outer[i:],outer[i+1:]):
            if a[-1].imag<500:break
            u,v=a[-1]-a[-2],b[1]-b[0]
            assert abs(u)*abs(v)>0 and (u.conjugate()*v).real>math.cos(math.radians(1))*abs(u)*abs(v),(label,a,b)
        return
    if c in 'ɏɇ':
        if c=='ɇ':
            assert min(abs(t.area) for t in clean.contours)>45000,label
        return
    if c=='ɀ':
        bar,=[e for e in paths[0] if len(e)==2 and 500<e[0].imag<650 and e[1].real-e[0].real>250]
        index=paths[0].index(bar)
        assert max(z.imag for e in paths[0][index+1:] for z in e)<=bar[-1].imag+.001,label
    low=min(p.imag for e in paths[0] for p in e)
    if c in 'Ţţ':
        assert -430<low<-375,label
    for n,edges in enumerate(paths):
        assert not invalid(edges),label
        if c=='ȡ' and n or n==2:continue
        limit=110 if c in 'Ţţ' else 575 if c=='ȡ' else (810 if c=='Ȣ' else 570)
        if c in 'ȵȿɀ':
            limit={'ȵ':750,'ȿ':730,'ɀ':665}[c]
        checked=0
        for i,b in enumerate(edges):
            a=edges[i-1]
            if len(b)==4:assert not loop(b),label
            if a[-1].imag>limit:continue
            if c in 'ȵȿɀ' and a[-1].real<600:continue
            if c=='ȡ' and a[-1].real<700:continue
            if c=='ȡ' and i==0:continue  # counter-facing shoulder
            u=a[-1]-a[-2]
            v=b[1]-b[0]
            prod=u.conjugate()*v
            assert min(abs(u),abs(v))>.001 and prod.real>0 and abs(math.atan2(prod.imag,prod.real))<math.radians(1),(label,i,a[-1],prod)
            checked+=1
        assert checked>=3,(label,n,checked)

def check_sheet(commands,label):
    from fontTools.pens.areaPen import AreaPen
    for part in contours(commands):
        area=AreaPen(None)
        replayRecording(part,area)
        # The smallest counters are the accented rings and the Ou triangles.
        c=chr(int(label[1][6:],16))
        floor=900 if c in 'Ȣȣ' else 2400 if c in 'ÅåŮůǺǻÅ' else 2600
        if area.value>0:
            assert area.value>=floor,(label,'small enclosed gap',area.value)
        edges=list(segments(part))
        for i,e in enumerate(edges):
            if len(e)!=2 or not .01<abs(e[0]-e[1])<50:
                continue
            prev,nxt=edges[i-1],edges[(i+1)%len(edges)]
            # A short ledge between a nearly parallel cap and a long
            # near-perpendicular curve is a leftover stem end.
            for a,b in ((prev,nxt),(nxt[::-1],prev[::-1])):
                u=e[-1]-e[0]
                v=b[1]-b[0]
                w=a[-1]-a[-2]
                if len(b)==4 and abs(b[-1]-b[0])>140 and abs(v)>40 and abs(w)>0:
                    assert not (abs((u/v).real)<.27*abs(u/v) and abs((u/w).real)>.96*abs(u/w)),(label,'ledge',i)


def modifier_checks(folder,sheet,style):
    from fontTools.pens.transformPen import TransformPen
    metrics=ET.parse(folder/'Modifiers.ttx')
    names={int(m.get('code'),0):m.get('name') for m in metrics.iter('map') if m.get('code')}
    widths={m.get('name'):int(m.get('width')) for m in metrics.iter('mtx')}
    forms={g.get('id'):g for g in ET.parse(folder/'Modifiers.svg').getroot()}
    for cp,c in [(0x1DFD2,'ƀ'),(0x1DFEF,'ȡ'),(0x1DFF1,'ȵ')]:
        name=names[cp]
        base,=[g for g in sheet if g.get('id')==f'glyph-{ord(c):04X}']
        factor=dm.STYLES[style].inherited
        dx=factor*(round(widths[name]/factor)-.605*round(float(base.get('data-advance'))/factor))/2
        expected,actual=RecordingPen(),RecordingPen()
        parse_path(base[0].get('d'),TransformPen(expected,(.605,0,0,.605,dx,575*factor)))
        parse_path(forms[name][0].get('d'),actual)
        label=style,hex(cp)
        assert len(expected.value)==len(actual.value),label
        for (op,a),(other,b) in zip(expected.value,actual.value):
            assert op==other and len(a)==len(b) and all(math.dist(x,y)<.001 for x,y in zip(a,b)),label

def audit(source):
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        sheet=ET.parse(Path(source,style,'Latin-Extended.svg')).getroot()
        modifier_checks(Path(source,style),sheet,style)
        for item in sheet:
            if len(item) and item.get('id','').startswith('glyph-'):
                pen=RecordingPen()
                parse_path(item[0].get('d'),pen)
                check_sheet(pen.value,(style,item.get('id')))
        for c in 'ƀŢţȡȢȣȵȿɀɇɏ':
            g,=[g for g in sheet if g.get('id')==f'glyph-{ord(c):04X}']
            pen=RecordingPen()
            parse_path(g[0].get('d'),pen)
            factor=dm.STYLES[style].inherited
            if style=='Monospace' and c in 'Ţţ':
                factor=dm.STYLES['Monospace'].cap/1460 if c=='Ţ' else 1
            check([(op,tuple((x/factor,y/factor) for x,y in pts)) for op,pts in pen.value],c,style)

if __name__=='__main__':
    audit('source')
