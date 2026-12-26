"""Audit mapped Unicode derivatives and modifier letters directly in the SVG sources."""
import design_metrics as dm
from pathlib import Path
from xml.etree import ElementTree as ET
import math,sys,json
import pathops
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
import sys
sys.path.insert(0, str(Path('aux').resolve()))
from nks_jobs import ordered
from script_sources import contour
from nks_mappings import mappings

def join_counts(commands):
    from site_evidence import contours,segments
    subtle=ledges=0
    for part in contours(commands):
        edges=list(segments(part))
        for i,b in enumerate(edges):
            a=edges[i-1]
            u,v=a[-1]-a[-2],b[1]-b[0]
            if not u or not v:continue
            angle=abs(math.degrees(math.atan2((u.conjugate()*v).imag,(u.conjugate()*v).real)))
            if (len(a)==4 or len(b)==4) and 1<angle<35:subtle+=1
            if len(b)==2 and .01<abs(v)<50 and angle>65 and len(a)==4:ledges+=1
    return [subtle,ledges]

def audit(root,style,overlay=None):
    factor=dm.STYLES[style].inherited
    source=root/'source'/style
    def resolve(p):
        q=overlay/'source'/style/p.name if overlay else p
        return q if q.exists() else p
    data={}
    for line in (root/'UnicodeData.txt').read_text().splitlines():
        r=line.split(';')
        if r[5] or r[2] in ('Lm','Sk') or 'MODIFIER' in r[1] or ' WITH ' in r[1]:
            data[int(r[0],16)]=r[5].split()
    wanted=set(data)|{int(t,16) for ds in data.values() for t in ds if not t.startswith('<')}
    catalog={}
    mods=set()
    for svg in sorted(source.glob('*.svg')):
        ttx=svg.with_suffix('.ttx')
        names={}
        widths={}
        if ttx.exists():
            codes,widths=mappings(resolve(ttx))
            for name,cp in codes:
                if cp in wanted:names.setdefault(name,set()).add(cp)
            if not names:continue
        for _,g in ET.iterparse(resolve(svg)):
            if not g.tag.endswith('}g'):continue
            key=g.get('id','')
            if key.startswith('glyph-'):
                cp=int(key[6:],16)
                if cp in wanted:catalog[cp]=(float(g.get('data-advance')),g[0].get('d') if len(g) else '')
            elif key in names:
                for cp in names[key]:
                    if svg.stem=='Modifiers':mods.add(cp)
                    catalog[cp]=(widths[key],g[0].get('d') if len(g) else '')
            g.clear()
    report={}
    for cp in sorted(catalog.keys() & data.keys()):
        width,d=catalog[cp]
        if not d:continue
        a=RecordingPen()
        parse_path(d,a)
        if cp in mods:
            pos,key=data[cp]
            assert pos in ('<sub>','<super>')
            adv,base=catalog[int(key,16)]
            assert width==(dm.MONO_ADVANCE if style=='Monospace' else round(dm.P1*round(.605*round(adv/dm.P1)))),(style,cp,width)
            b=RecordingPen()
            parse_path(base,TransformPen(b,(.605,0,0,.605,(width-.605*adv)/2 if style=='Monospace' else
                dm.P1*(round(width/dm.P1)-.605*round(adv/dm.P1))/2,
                (575 if style=='Monospace' and f'{cp:04X}' in json.loads(Path('tests/optical-masters.json').read_text())[style] else 575*(dm.STYLES[style].inherited)) if pos=='<super>' else 0)))
            l,r=contour(a.value),contour(b.value)
            if len(l)!=len(r) or any(op!=oq or len(p)!=len(q) or any(math.dist(x,y)>.01 for x,y in zip(p,q)) for (op,p),(oq,q) in zip(l,r)):
                raise ValueError((style,'modifier mismatch',hex(cp),key))
        shape=pathops.Path()
        a.replay(shape.getPen())
        clean=pathops.simplify(shape)
        holes=[abs(c.area) for c in clean.contours if c.clockwise!=clean.clockwise]
        # Preserve the counters of script E. Only the reviewed stroke
        # intersections have the larger clearance requirement.
        if cp in (0x2279,0x2280,0x2281,0x22E0,0x2ADC,0xF98D,0xFA93,
                  0xFAB6,0x2F8D9,0x2F916,0x2F927,0x2F969,0x2F9B1,0x2F9D6,0x2F9F1):
            assert len(shape)==len(clean),(style,hex(cp),'intersecting contours')
            assert not holes or min(holes)>1300*factor**2,(style,hex(cp),'residual gap',min(holes))
        if cp==0x1D4D4:
            assert len(holes)==1 and min(holes)>720*factor**2,(style,hex(cp),'script E counter')
        if cp in mods or 0xA700<=cp<=0xA707:
            assert len(shape)==len(clean) and abs(abs(clean.area)-(abs(shape.area) if holes else sum(abs(c.area) for c in shape.contours)))<1,(style,hex(cp),'overlap or crossing')
            assert min(holes,default=2000)>=900*factor**2,(style,hex(cp),'small enclosed gap')
        if 0xA700<=cp<=0xA707:
            assert len(clean)==1+cp%2 and not holes,(style,hex(cp),'tone mark')
            start=a.value[0][1][0]
            closing=a.value[next(i for i,t in enumerate(a.value) if t[0]=='closePath')-1]
            assert closing[0]=='curveTo' and math.dist(closing[1][-1],start)<.001,(style,hex(cp),'terminal closure')
            assert abs(closing[1][-2][1]-start[1])<.001 and closing[1][0][1]<start[1],(style,hex(cp),'terminal tangent')
        report[f'{cp:04X}']=[len(shape),len(clean),len(holes),round(min(holes,default=0),2)]+join_counts(a.value)
    assert mods and mods.issubset({int(k,16) for k in report}),style
    print(style,len(report),len(mods),flush=True)
    return report

def compare(style,current,expected):
    assert current.keys()==expected.keys(),(style,'derived repertoire',current.keys() ^ expected.keys())
    for cp,values in current.items():
        ref=expected[cp]
        # Contour count before and after union, hole count, smallest counter,
        # shallow tangent breaks and short ledges. No exact outline matching.
        assert values[:3]==ref[:3],(style,cp,'topology',values,ref)
        assert values[3]+.05>=ref[3]*.99,(style,cp,'narrower counter',values,ref)
        assert all(a<=b for a,b in zip(values[4:],ref[4:])),(style,cp,'new join anomaly',values,ref)

def audit_style(style):
    return audit(Path('.'),style)


if __name__=='__main__':
    expected=json.loads(Path('tests/fixtures/derived-joins.json').read_text())
    styles=('Regular','SemiBold','Bold','Italic','Monospace')
    for style, result in zip(styles,ordered(audit_style,styles)):
        compare(style,result,expected[style])
