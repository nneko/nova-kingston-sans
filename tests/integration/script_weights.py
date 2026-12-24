"""Monitor stroke mass independently for each new script, style and glyph."""
from pathlib import Path
from statistics import median
import csv
import json
from xml.etree import ElementTree as ET
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.svgLib.path import parse_path

def weight(d):
    a,p=AreaPen(None),PerimeterPen(None)
    parse_path(d,a)
    parse_path(d,p)
    return abs(2*a.value/p.value) if p.value else 0

def measure():
    result={}
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        for scripts in json.loads(Path('source/family.json').read_text()).values():
            for script in scripts:
                sheet=Path('source',style,script.capitalize()+'.svg')
                glyphs={g.get('id'):round(weight(g[0].get('d')),3) for g in ET.parse(sheet).getroot()}
                assert glyphs
                result[style+'/'+script]=glyphs
    return result

if __name__=='__main__':
    values=measure()
    expected=json.loads(Path('tests/fixtures/script-weight.json').read_text())
    assert values.keys()==expected.keys()
    medians={}
    for key,glyphs in values.items():
        assert glyphs.keys()==expected[key].keys(),key
        for name,w in glyphs.items():
            ref=expected[key][name]
            assert abs(w-ref)<=max(.25,.01*ref),(key,name,w,ref)
        medians[key]=median(w for w in glyphs.values() if w>20)
    for key in medians:
        style,script=key.split('/')
        if style=='Regular':
            r,s,b=[medians[x+'/'+script] for x in ('Regular','SemiBold','Bold')]
            assert r<s<b,(script,r,s,b)
    print(len(values),'script sheets checked',sum(map(len,values.values())),'glyph weights')
