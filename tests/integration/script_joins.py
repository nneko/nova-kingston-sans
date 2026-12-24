"""Flag new sites independently of the stricter zero-warning family check."""
from collections import Counter
import ast
import csv
from pathlib import Path
import sys
import json

def inventory(file):
    result=Counter()
    with Path(file).open() as stream:
        for row in csv.DictReader(stream):
            a,b=ast.literal_eval(row['Detail'])[:2]
            kind=row['Indicator']
            if kind=='dimple':
                kind=b if isinstance(b,str) else 'turn'
                site=str(a)
            else:
                site=f'{a or 0:.3f},{b or 0:.3f}'
            result[(row['Face'],row['Glyph'],kind,site)]+=1
    return result

if __name__=='__main__':
    root=Path('build/expanded')
    styles=('Regular','SemiBold','Bold','Italic','Monospace')
    for suffix in json.loads(Path('source/family.json').read_text()):
        for style in styles:
            assert (root/f'NovaKingstonSans{suffix}-{style}.otf').is_file()
    with open('tests/fixtures/script-sites.csv') as stream:
        expected=Counter(tuple(row) for row in csv.reader(stream))
    actual=inventory(sys.argv[1] if len(sys.argv)>1 else root/'review.csv')
    new=actual-expected
    if new:
        raise SystemExit(f'{sum(new.values())} new geometry sites, including {new.most_common(3)}')
    print('No additional geometry sites. Outstanding indicators',sum(actual.values()))
