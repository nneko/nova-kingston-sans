"""Check ink separation on the editable sheets, independent of advances."""
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from fontTools.pens.boundsPen import BoundsPen
import sys
sys.path.insert(0, str(Path('aux').resolve()))
from nks_jobs import ordered
from nks_vectors import vectors
from fontTools.pens.recordingPen import replayRecording

STYLES=('Regular','SemiBold','Bold','Italic','Monospace')
GAP=200

def boxes(sheet):
    for key, attr, view, commands in vectors(sheet):
        x,y,w,h=map(float,view.split())
        assert x==y==0 and min(w,h)>0
        transform=re.fullmatch(r'translate\(([-.0-9]+) ([-.0-9]+)\) scale\(1 -1\)',attr)
        assert transform is not None,(sheet,key)
        dx,dy=map(float,transform.groups())
        pen=BoundsPen(None)
        replayRecording(commands,pen)
        yield key,pen.bounds,dx,dy,w,h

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
    tasks=[(style,script,Path('source',style,script.capitalize()+'.svg'))
           for scripts in json.loads(Path('source/family.json').read_text()).values()
           for script in scripts for style in STYLES]
    tasks.sort(key=lambda t:-t[2].stat().st_size)
    for (style,script,_),(n,bad) in zip(tasks,ordered(check,[t[2] for t in tasks])):
        assert n>0
        total+=n
        errors.extend((style,script,*pair) for pair in bad)
    assert not errors,(len(errors),errors[:8])
    print(total,'glyphs passed sheet spacing and clipping checks')
