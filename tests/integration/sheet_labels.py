"""Check every label against the mapping used to build its sheet."""
from collections import defaultdict
from pathlib import Path
import json
from xml.etree import ElementTree as ET

import sys
sys.path.insert(0,'aux')
from nks_mappings import mappings

def verify(sheet):
    mapping=defaultdict(set)
    codes,_=mappings(sheet.with_suffix('.ttx'))
    for name,cp in codes:
        mapping[name].add(cp)
    root=ET.parse(sheet).getroot()
    _,_,width,height=map(float,root.get('viewBox').split())
    for g in root:
        key=g.get('id')
        wanted=' '.join('U+%04X'%c for c in sorted(mapping[key])) or 'unencoded · '+key
        assert len(g)==2 and g[1].tag.endswith('}text') and g[1].text==wanted,(sheet,key)
        x,y=map(float,g.get('transform').split(')')[0].split('(')[1].split())
        label=g[1]
        assert label.get('transform')=='scale(1 -1)'
        assert 0<x+float(label.get('x'))<width and y<y+float(label.get('y'))<height,(sheet,key)
    return len(root)

if __name__=='__main__':
    groups=json.loads(Path('source/family.json').read_text())
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        print(style,sum(verify(Path('source',style,s.capitalize()+'.svg')) for group in groups.values() for s in group),flush=True)
