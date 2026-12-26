"""Cross-check source identities and nominal advances against Unicode 17."""
import design_metrics as dm
from pathlib import Path
import csv
from fontTools.ttLib import TTFont
from xml.etree import ElementTree as ET

def check():
    with Path('tests/fixtures/han-sources.csv').open() as file:
        official={int(row['Unicode'][2:],16):row['IRG'] for row in csv.DictReader(file)}
    assert len(official)==71758 and all(official.values())
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        seen=set()
        for suffix,blocks in [('One',range(1,12)),('Two',range(12,22))]:
            path=Path('build/expanded',f'NovaKingstonSansExtendedHan{suffix}-{style}.otf')
            with TTFont(path) as t:
                cmap=t.getBestCmap()
                for n in blocks:
                    stem=Path('source',style,f'Han{n:02}')
                    names={int(m.get('code'),16):m.get('name') for m in ET.parse(stem.with_suffix('.ttx')).iter('map')}
                    assert names and not seen.intersection(names)
                    seen.update(names)
                    drawn={g.get('id') for g in ET.parse(stem.with_suffix('.svg')).getroot() if g[0].get('d','').strip()}
                    assert set(names.values())==drawn
                    for cp,name in names.items():
                        assert cp in official and name==cmap[cp] and name==f'han{n:02}{cp}'
                        assert t['hmtx'][name][0]==(dm.MONO_ADVANCE if style=='Monospace' else 2160)
        assert seen==set(official)
        print(style,len(seen),'Han IRG assignments and advances verified')
if __name__=='__main__':
    check()
