"""Check ink intersections after substitutions and mark placement."""
import json
from pathlib import Path
import pathops
import uharfbuzz as hb
from fontTools.pens.transformPen import TransformPen

def overlaps(a,b):
    l,t,r,u=a.bounds
    x,y,z,w=b.bounds
    if r<=x or z<=l or u<=y or w<=t:
        return False
    return abs(pathops.op(a,b,pathops.PathOp.INTERSECTION).area)

def check(font,text):
    buf=hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font,buf)
    x=y=0
    seen=[]
    for g,p in zip(buf.glyph_infos,buf.glyph_positions):
        assert g.codepoint,(text,g.cluster)
        path=pathops.Path()
        pen=TransformPen(path.getPen(),(1,0,0,1,x+p.x_offset,y+p.y_offset))
        font.draw_glyph_with_pen(g.codepoint,pen)
        if len(path):
            for cluster,old in seen:
                if cluster!=g.cluster and (area:=overlaps(old,path)):
                    yield (cluster,g.cluster,round(area,2))
            seen.append((g.cluster,path))
        x+=p.x_advance
        y+=p.y_advance

groups=json.loads(Path('source/family.json').read_text())
cases=json.loads(Path('tests/fixtures/noto-shaping.json').read_text())
errors=[]
count=0
for st in ('Regular','SemiBold','Bold','Italic','Monospace'):
    for group,scripts in groups.items():
        font=hb.Font(hb.Face(Path('build/expanded',f'NovaKingstonSans{group}-{st}.otf').read_bytes()))
        for key in cases:
            face,script,text=key.split('/')
            if face!=st or script not in scripts:
                continue
            count+=1
            for i,j,area in check(font,text+" "+text):
                assert not min(i,j)<len(text)<max(i,j),(key,'cross-space collision',i,j,area)
            for pair in check(font,text):
                errors.append((key,pair))

# Bound pre-existing contact across clusters. Connected letters and headlines
# can intersect. Matching a prior measurement alone does not certify intent.
from collections import defaultdict
expected=json.loads(Path('tests/fixtures/cluster-contacts-2.1.0.json').read_text())
contacts=defaultdict(list)
for key,(i,j,area) in errors:
    contacts[key,i,j].append(area)
limits=defaultdict(list)
for key,records in expected.items():
    assert key in cases
    for i,j,area in records:
        limits[key,i,j].append(area)
assert contacts.keys()==limits.keys(),contacts.keys()^limits.keys()
for key,values in contacts.items():
    assert len(values)==len(limits[key]),key
    for current,previous in zip(sorted(values),sorted(limits[key])):
        assert current<=previous+.01,(key,current,previous)
assert count==len(cases)
print(count,'shaped runs and repeated runs passed. Existing cross-cluster contacts',len(errors))
