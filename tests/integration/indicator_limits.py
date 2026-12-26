"""Count geometry warnings by character, never by control-point index.

The approved Latin scope can evolve within the reviewed per-glyph limits.
No additional local pinches or double overshoots are allowed.
"""
import csv
import json
from collections import Counter
from pathlib import Path

from design_rules import EDITABLE

# Keep original inventory checks for newly edited letters with no optical allowance.
CODES = {k.split('/')[1] for k in json.loads(Path('tests/fixtures/curve-limits.json').read_text())}


def key(style,code):
    return style+'/'+code


def compare_inventory(path):
    def inventory(p):
        with p.open() as stream:
            return Counter((r['Style'],r['Code'],r.get('Indicator','pinch'))
                           for r in csv.DictReader(stream))
    old=inventory(Path('tests/fixtures')/path.name)
    actual=inventory(path)
    if path.name=='joins.csv':
        # A change in curve layout can move an inflection to a segment boundary.
        # Limit each warning category independently on the editable forms.
        limits=json.loads(Path('tests/fixtures/curve-limits.json').read_text())
        for style,code,kind in list(old):
            if code in CODES:
                del old[style,code,kind]
        for item,kinds in limits.items():
            style,code=item.split('/')
            for kind,count in kinds['joins'].items():
                old[style,code,kind]=count
    # For the changed sites require exact locations, kinds and multiplicity.
    # A pinch also has to match both measured angles.
    pins=json.loads(Path('tests/fixtures/indicator-sites-2.1.0.json').read_text())
    fields=['X','Y','NearDegrees','FarDegrees'] if path.name=='pinches.csv' else ['X','Y']
    expected={tuple(k.split('/')):v for k,v in pins.items()
              if k.endswith('/pinch')==(path.name=='pinches.csv')}
    observed={k:[] for k in expected}
    with path.open(newline='') as stream:
        for r in csv.DictReader(stream):
            k=(r['Style'],r['Code'],r.get('Indicator','pinch'))
            if k in observed:
                observed[k].append([float(r[f]) for f in fields])
    for k,sites in expected.items():
        assert sorted(observed[k])==sorted(sites),(path,k,observed[k],sites)
        old[k]=len(sites)
    assert not (actual-old),(path,(actual-old).most_common(20))


def check_curves(report,summary):
    with open('tests/manifest.csv') as f:
        affected={r['Batch'] for r in csv.DictReader(f) if r['Unicode'] in CODES}
    def protected_groups(text):
        return [line for line in text.splitlines() if line.split(',')[1] not in affected]
    assert protected_groups(summary)==protected_groups(Path('tests/fixtures/dimples-2.1.0.sha256').read_text())
    limits=json.loads(Path('tests/fixtures/curve-limits.json').read_text())
    exact=json.loads(Path('tests/fixtures/curve-sites-2.1.0.json').read_text())
    seen={k:[] for k in exact}
    counts=Counter()
    with report.open() as stream:
        for row in csv.DictReader(stream):
            if row['Code'] not in CODES:
                continue
            item=key(row['Style'],row['Code'])
            indicator=row['IndicatorOrReverseDegrees']
            if item in exact:
                seen[item].append(indicator if indicator=='inflection' else float(indicator))
                continue
            category='inflections' if indicator=='inflection' else 'turns'
            counts[item,category]+=1
            assert counts[item,category]<=limits[item][category],(row,limits[item])
            if category=='turns':
                assert float(indicator)<=limits[item]['angle'],(row,limits[item])

    for item,values in exact.items():
        assert seen[item]==values,(item,seen[item],values)
