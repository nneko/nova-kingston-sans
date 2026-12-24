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
    assert not (actual-old),(path,(actual-old).most_common(20))


def check_curves(report,summary):
    with open('tests/manifest.csv') as f:
        affected={r['Batch'] for r in csv.DictReader(f) if r['Unicode'] in CODES}
    def protected_groups(text):
        return [line for line in text.splitlines() if line.split(',')[1] not in affected]
    assert protected_groups(summary)==protected_groups(Path('tests/fixtures/dimples.sha256').read_text())
    limits=json.loads(Path('tests/fixtures/curve-limits.json').read_text())
    counts=Counter()
    with report.open() as stream:
        for row in csv.DictReader(stream):
            if row['Code'] not in CODES:
                continue
            item=key(row['Style'],row['Code'])
            indicator=row['IndicatorOrReverseDegrees']
            category='inflections' if indicator=='inflection' else 'turns'
            counts[item,category]+=1
            assert counts[item,category]<=limits[item][category],(row,limits[item])
            if category=='turns':
                assert float(indicator)<=limits[item]['angle'],(row,limits[item])
