"""Compare shaped clusters and contextual forms to the pinned upstream fixtures."""
import json
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont

groups = json.loads(Path('source/family.json').read_text())
cases = json.loads(Path('tests/fixtures/noto-shaping.json').read_text())
seen = set()
for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
    for suffix, scripts in groups.items():
        path = Path('build/expanded', f'NovaKingstonSans{suffix}-{style}.otf')
        font = hb.Font(hb.Face(path.read_bytes()))
        with TTFont(path) as t:
            for key, expected in cases.items():
                face, script, text = key.split('/')
                if face != style or script not in scripts:
                    continue
                buf = hb.Buffer()
                buf.add_str(text)
                buf.guess_segment_properties()
                hb.shape(font,buf)
                actual = [[info.cluster,t.getGlyphName(info.codepoint)] for info in buf.glyph_infos]
                assert actual == expected, (key, actual, expected)
                seen.add(key)
assert seen == set(cases)
pairs={tuple(k.split('/')[:2]) for k in seen}
assert len(pairs)>=95
from symbol_cells import audit
from direct_maps import verify
for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
    audit(style)
    assert verify(style,"ExtendedSymbols",["geometry"])==15
    pairs.add((style,"geometry"))
    assert verify(style,"ExtendedSymbols",["notation"])==43
    pairs.add((style,"notation"))
    assert verify(style,"ExtendedSymbols",["outlined"])==19
    pairs.add((style,"outlined"))
    for group,scripts in groups.items():
        if group in ('ExtendedLetters','ExtendedMathematics','ExtendedSigns','ExtendedHanOne','ExtendedHanTwo','ExtendedHistoric','ExtendedAsian','ExtendedAmerican','ExtendedAfrican'):
            # Shared joiners and dotted circles resolve to the core cmap.
            # The contextual scripts are checked separately below.
            scripts=[sc for sc in scripts if sc not in ('adlam','mongolian','tibetan')]
            checked=verify(style,group,scripts)
            print(style,group,checked,'direct maps checked')
            pairs.update((style,sc) for sc in scripts)
    pairs.update([(style,'cells'),(style,'phonetics')])
assert pairs=={(style,script) for style in ('Regular','SemiBold','Bold','Italic','Monospace')
              for scripts in groups.values() for script in scripts}
print(len(seen),'Noto shaping comparisons passed')

# All seven additions have both a contextual sample above and a direct inventory.
import xml.etree.ElementTree as ET
for sc,total in {'adlam':88,'balinese':127,'javanese':90,'mongolian':168,
                 'syriac':88,'taitham':127,'tibetan':207}.items():
    group=next(k for k,v in groups.items() if sc in v)
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        assert any(key.startswith(style+'/'+sc+'/') for key in seen)
        stem=Path('source',style,sc.capitalize())
        maps={int(m.get('code'),16):m.get('name') for m in ET.parse(stem.with_suffix('.ttx')).iter('map')}
        with TTFont(Path('build/expanded',f'NovaKingstonSans{group}-{style}.otf')) as t:
            cmap=t.getBestCmap()
            own=set(maps)-{0x200c,0x200d,0x25cc}
            assert len(own)==total,(sc,len(own))
            for cp in own:
                assert cmap.get(cp)==maps[cp],(style,sc,cp)
                if style=='Monospace':
                    assert t['hmtx'][cmap[cp]][0] in (0,1600)
