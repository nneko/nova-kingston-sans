"""Account for every compiled slot including contextual and shared programs."""
import csv
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from fontTools.ttLib import TTFont

root=Path('build/expanded')
groups=json.loads(Path('source/family.json').read_text())
styles=('Regular','SemiBold','Bold','Italic','Monospace')
expected={f'NovaKingstonSans{x}-{s}' for x in groups for s in styles}
assert {p.stem for p in root.glob('*.otf')}==expected
inventory={}
rows=[]
for style in styles:
    total=0
    with TTFont(f'build/core/opentype/NovaKingstonSans-{style}.otf') as core:
        for suffix,scripts in groups.items():
            name=f'NovaKingstonSans{suffix}-{style}'
            with TTFont(root/(name+'.otf')) as f:
                order=f.getGlyphOrder()
                actual=set(order)
                cmap=f.getBestCmap()
                assert len(actual)==len(order)==f['maxp'].numGlyphs<=65535,name
                assert set(cmap.values())<=actual and order[0]=='.notdef',name
                assert actual==set(f['hmtx'].metrics)==set(f['CFF '].cff[0].CharStrings.keys()),name
                direct={cp:g for cp,g in core.getBestCmap().items()
                        if not suffix or 32<=cp<127 or cp in (160,0x200c,0x200d,0x25cc)}
                master=set()
                for script in scripts:
                    src=Path('source',style,script.capitalize())
                    ids=[g.attrib['id'] for g in ET.parse(src.with_suffix('.svg')).getroot()]
                    assert len(ids)==len(set(ids)) and not master.intersection(ids),(name,script)
                    master.update(ids)
                    for m in ET.parse(src.with_suffix('.ttx')).iter('map'):
                        if m.get('code'):
                            direct.setdefault(int(m.get('code'),0),m.get('name'))
                assert direct==cmap,(name,len(direct),len(cmap))
                assert master<=actual and actual-master<=set(core.getGlyphOrder()),name
                for g in actual-master:
                    assert core['hmtx'][g][0]==f['hmtx'][g][0],(name,g)
                if style=='Regular':
                    inventory[suffix]=(master,cmap)
                else:
                    assert inventory[suffix]==(master,cmap),name
                total+=len(order)
                rows.append((name,len(order),len(master),len(actual-master),len(actual-set(cmap.values()))))
    print(style,total,'slots verified',flush=True)
with (root/'SlotInventory.csv').open('w',newline='') as stream:
    writer=csv.writer(stream)
    writer.writerow(['Face','Slots','Added','Core including shared copies','Indirect including .notdef'])
    writer.writerows(rows)
