"""Check ink separation on the editable sheets, independent of advances."""
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path

STYLES=('Regular','SemiBold','Bold','Italic','Monospace')
GAP=200

def boxes(sheet):
    svg=ET.parse(sheet).getroot()
    x,y,w,h=map(float,svg.get('viewBox').split())
    assert x==y==0 and min(w,h)>0
    for g in svg:
        transform=re.fullmatch(r'translate\(([-.0-9]+) ([-.0-9]+)\) scale\(1 -1\)',g.get('transform'))
        assert transform is not None,(sheet,g.get('id'))
        dx,dy=map(float,transform.groups())
        pen=BoundsPen(None)
        parse_path(g[0].get('d'),pen)
        yield g.get('id'),pen.bounds,dx,dy,w,h

def check(sheet):
    occupied=[]
    bad=[]
    count=0
    for key,bounds,x,y,w,h in boxes(sheet):
        count+=1
        if bounds is None:
            continue
        a,b,c,d=bounds
        left,top,right,bottom=x+a,y-d,x+c,y-b
        if min(left,top,w-right,h-bottom)<GAP/2:
            bad.append((key,'outside margin'))
        occupied.append((top,bottom,left,right,key))
    active=[]
    for top,bottom,left,right,key in sorted(occupied):
        active=[v for v in active if v[0]+GAP>top]
        for _,lo,hi,other in active:
            if hi+GAP>left and right+GAP>lo:
                bad.append((key,other))
        active.append((bottom,left,right,key))
    return count,bad

if __name__=='__main__':
    total=0
    errors=[]
    for scripts in json.loads(Path('source/family.json').read_text()).values():
        for script in scripts:
            for style in STYLES:
                n,bad=check(Path('source',style,script.capitalize()+'.svg'))
                assert n>0
                total+=n
                errors.extend((style,script,*pair) for pair in bad)
    assert not errors,(len(errors),errors[:8])
    print(total,'glyphs passed sheet spacing and clipping checks')
